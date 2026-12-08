"""Telegram bot: admin (seller) commands, store-owner onboarding, cameras, reviews, test videos.

    python -m server.bot
"""
from __future__ import annotations

import json
import logging
import threading
import time
from pathlib import Path

import cv2

from .crypto import Vault
from .hours import is_open, parse_hours
from .db import DAY, REQUIRED_ZONES, Database, missing_zone_hint, store_zone_summary
from .settings import Settings, load_settings
from .sources import BRANDS, build_rtsp_url, grab_frame, mask_url
from .telegram import Telegram, TelegramError
from .worker import has_zones, media_dir

log = logging.getLogger("bot")

BTN_CAMERAS = "📷 Kameralar"
BTN_ADD = "➕ Kamera qo'shish"
BTN_STATUS = "📊 Holat"
BTN_TEST = "🎬 Sinov videosi"
OWNER_MENU = {"keyboard": [[BTN_CAMERAS, BTN_ADD], [BTN_STATUS, BTN_TEST]], "resize_keyboard": True}

STATUS_LABEL = {"new": "🆕", "confirmed": "✅ tasdiqlangan", "false_alarm": "❌ yolg'on signal"}


def fmt_date(ts: float) -> str:
    return time.strftime("%d.%m.%Y", time.localtime(ts)) if ts else "—"


def ago(ts: float | None) -> str:
    if not ts:
        return "hech qachon"
    s = int(time.time() - ts)
    return f"{s} s oldin" if s < 120 else f"{s // 60} daq oldin" if s < 7200 else f"{s // 3600} soat oldin"


class Bot:
    def __init__(self, settings: Settings, db: Database | None = None, tg: Telegram | None = None):
        self.s = settings
        self.db = db or Database(settings.db_path)
        self.tg = tg or Telegram(settings.bot_token, settings.telegram_api)
        self.vault = Vault(settings.secret_key)
        self.state: dict[int, dict] = {}   # chat_id -> conversation state (camera wizard)
        self.offset = 0

    # ------------------------------------------------------------------ helpers
    def send(self, chat, text, markup=None):
        try:
            return self.tg.send_message(chat, text, markup)
        except TelegramError as e:
            log.warning("sendMessage %s: %s", chat, e)

    def webapp_button(self, text: str, kind: str, target_id: int) -> dict | None:
        if not self.s.public_url.startswith("https://"):
            return None
        return {"text": text, "web_app": {"url": f"{self.s.public_url}/app?t={kind}&id={target_id}"}}

    def owner_store(self, chat_id: int) -> dict | None:
        stores = self.db.stores_of(chat_id)
        if not stores:
            return None
        sel = self.state.get(chat_id, {}).get("store_id")
        return next((s for s in stores if s["id"] == sel), stores[0])

    def store_line(self, s: dict) -> str:
        active = self.db.is_active(s)
        mark = "🟢" if active else ("⏸" if s["status"] == "paused" else "🔴")
        cams = self.db.cameras(s["id"])
        online = sum(1 for c in cams if c["last_frame_at"] and time.time() - c["last_frame_at"] < 120)
        return (f"{mark} #{s['id']} {s['name']} — {fmt_date(s['paid_until'])} gacha · kod {s['code']} · "
                f"kamera {online}/{len(cams)} onlayn · egalar {len(self.db.owner_chats(s['id']))}")

    # ------------------------------------------------------------------ dispatch
    def handle(self, upd: dict) -> None:
        if cq := upd.get("callback_query"):
            return self.on_callback(cq)
        msg = upd.get("message")
        if not msg:
            return
        chat = msg["chat"]["id"]
        text = (msg.get("text") or "").strip()
        if msg.get("video") or (msg.get("document") or {}).get("mime_type", "").startswith("video"):
            return self.on_video(msg)
        if text.startswith("/"):
            cmd, _, arg = text.partition(" ")
            cmd = cmd.split("@")[0].lower()
            self.state.pop(chat, None) if cmd != "/start" else None
            if self.s.is_admin(chat) and cmd in ADMIN_COMMANDS:
                return ADMIN_COMMANDS[cmd](self, chat, arg.strip())
            if cmd in COMMANDS:
                return COMMANDS[cmd](self, chat, arg.strip(), msg)
            return self.send(chat, "Noma'lum buyruq. /yordam")
        if chat in self.state and "step" in self.state[chat]:
            return self.wizard_input(chat, text)
        if self.s.is_admin(chat) and "new_store" in self.state.get(chat, {}):
            if text.isdigit() and 1 <= int(text) <= 3650:
                return self._create_store(chat, self.state[chat]["new_store"], int(text))
            return self.send(chat, "Kunlar sonini raqam bilan yozing (1–3650) yoki tugmani bosing.")
        if text == BTN_CAMERAS:
            return self.cmd_cameras(chat)
        if text == BTN_ADD:
            return self.cmd_add_camera(chat)
        if text == BTN_STATUS:
            return self.cmd_status(chat, "", msg)
        if text == BTN_TEST:
            return self.send(chat, "🎬 Telefon yoki kameradan olingan videoni (20 MB gacha) shu yerga yuboring. "
                                   "Keyin zonalarni chizasiz va natijani olasiz.")
        if text.upper().replace(" ", "").isalnum() and len(text.replace(" ", "")) == 6:
            return self.cmd_start(chat, text, msg)
        self.send(chat, "Menyudan tanlang yoki /yordam")

    # ------------------------------------------------------------------ owner commands
    def cmd_start(self, chat, arg, msg):
        if arg:
            store = self.db.store_by_code(arg)
            if not store:
                return self.send(chat, "❌ Kod noto'g'ri. Kodni sotuvchidan oling.")
            name = (msg.get("from") or {}).get("first_name")
            self.db.add_owner(store["id"], chat, name)
            self.state[chat] = {"store_id": store["id"]}
            for a in self.s.admin_ids:
                self.send(a, f"👤 {name or chat} «{store['name']}» do'koniga ulandi")
            return self.send(chat, f"✅ «{store['name']}» do'koniga ulandingiz.\n"
                                   f"Obuna: {fmt_date(store['paid_until'])} gacha.\n\n"
                                   f"Endi «{BTN_ADD}» tugmasini bosing.", OWNER_MENU)
        if self.db.stores_of(chat):
            return self.send(chat, "Xush kelibsiz! Menyudan tanlang.", OWNER_MENU)
        extra = "\nSiz admin sifatida ro'yxatdasiz: /admin" if self.s.is_admin(chat) else ""
        self.send(chat, f"👋 Camera AI — do'koningizdagi o'g'irlikni aniqlovchi xizmat.\n\n"
                        f"Sotuvchidan olgan 6 belgili kodni yuboring.\nSizning chat ID: {chat}{extra}")

    def cmd_help(self, chat, arg, msg):
        lines = [f"{BTN_CAMERAS} — kameralar va zonalar", f"{BTN_ADD} — yangi kamera",
                 f"{BTN_STATUS} — obuna va signallar", f"{BTN_TEST} — video yuborib sinash",
                 "/ishvaqti 08-23 — do'kon ish vaqti (yopiq paytda tahlil o'chadi)",
                 "/start KOD — do'konga ulanish"]
        if self.s.is_admin(chat):
            lines.append("\nAdmin: /admin")
        self.send(chat, "\n".join(lines))

    def cmd_status(self, chat, arg, msg):
        stores = self.db.stores_of(chat)
        if not stores:
            return self.send(chat, "Siz hali do'konga ulanmagansiz. Kodni yuboring.")
        out = []
        for s in stores:
            st = self.db.stats(s["id"], time.time() - 30 * DAY)
            out.append(self.store_line(s) + f"\n   30 kunda signal: {st.get('total', 0)} "
                       f"(tasdiq {st.get('confirmed', 0)}, yolg'on {st.get('false_alarm', 0)})")
            cams = self.db.cameras(s["id"])
            for c in cams:
                out.append(f"   📷 {c['name']}: {'zonalar ✅' if has_zones(c) else 'zonalar yo‘q (tahlil qilinmaydi)'}, "
                           f"oxirgi kadr {ago(c['last_frame_at'])}" + (f", xato: {c['last_error']}" if c['last_error'] else ""))
            if cams:
                summary = store_zone_summary(cams)
                out.append("   Zonalar: " + " · ".join(
                    f"{'✅' if v else '❗'} {REQUIRED_ZONES[k]}" + (f" ({', '.join(v)})" if v else "")
                    for k, v in summary.items()))
                hint = missing_zone_hint(summary)
                if hint:
                    out.append("   💡 " + hint)
        self.send(chat, "\n".join(out))

    def cmd_cameras(self, chat):
        store = self.owner_store(chat)
        if not store:
            return self.send(chat, "Avval do'kon kodini yuboring.")
        cams = self.db.cameras(store["id"])
        if not cams:
            return self.send(chat, f"Kamera yo'q. «{BTN_ADD}» ni bosing.")
        for c in cams:
            row = []
            b = self.webapp_button("✏️ Zonalar", "camera", c["id"])
            if b:
                row.append(b)
            row += [{"text": "🔄 Tekshirish", "callback_data": f"camtest:{c['id']}"},
                    {"text": "🗑", "callback_data": f"camdel:{c['id']}"}]
            self.send(chat, f"📷 {c['name']} ({c['kind']})\nZonalar: {'✅' if has_zones(c) else '❗ chizilmagan'} · "
                            f"oxirgi kadr: {ago(c['last_frame_at'])}", {"inline_keyboard": [row]})

    # ------------------------------------------------------------------ camera wizard
    def cmd_add_camera(self, chat):
        store = self.owner_store(chat)
        if not store:
            return self.send(chat, "Avval do'kon kodini yuboring.")
        self.state[chat] = {"store_id": store["id"]}
        kb = [[{"text": "🔍 Avtomatik — har qanday marka (tavsiya)", "callback_data": "brand:auto"}],
              [{"text": "Hikvision", "callback_data": "brand:hikvision"},
               {"text": "Dahua", "callback_data": "brand:dahua"}],
              [{"text": "RTSP manzil (boshqa)", "callback_data": "brand:url"}],
              [{"text": "EZVIZ / Hik-Connect bulut", "callback_data": "brand:ezviz"}]]
        self.send(chat, "Kamera yoki registrator markasini tanlang:", {"inline_keyboard": kb})

    WIZARD = {
        "hikvision": [("host", "Registrator/kamera IP manzili yoki domeni (masalan 85.12.34.56 yoki myshop.ddns.net):"),
                      ("port", "RTSP port (odatda 554). O'zgarmagan bo'lsa 554 yozing:"),
                      ("user", "Login (odatda admin):"), ("password", "Parol:"),
                      ("channel", "Kanal raqami (registratorda 1, 2, 3...; bitta kamera bo'lsa 1):"),
                      ("name", "Kameraga nom bering (masalan «Kassa» yoki «Eshik»):")],
        "url": [("url", "To'liq RTSP manzilni yuboring (rtsp://login:parol@ip:554/...):"),
                ("name", "Kameraga nom bering:")],
        "ezviz": [("serial", "Qurilma seriya raqami (yorliqda, masalan BA1234567):"),
                  ("code", "Yorliqdagi 6 harfli Verification code:"),
                  ("channel", "Kanal raqami (bitta kamera bo'lsa 1):"),
                  ("name", "Kameraga nom bering:")],
    }
    WIZARD["dahua"] = WIZARD["hikvision"]
    WIZARD["auto"] = [
        ("host", "Registrator (yoki kamera) manzili: tashqi IP yoki DDNS (masalan 85.12.34.56 yoki myshop.ddns.net):"),
        ("port", "RTSP port (odatda 554; bilmasangiz 554 yozing):"),
        ("user", "Registrator logini (odatda admin):"),
        ("password", "Registrator paroli:")]

    def wizard_input(self, chat, text):
        st = self.state[chat]
        steps = self.WIZARD[st["brand"]]
        key, _ = steps[st["step"]]
        if key in ("port", "channel") and not text.isdigit():
            return self.send(chat, "Faqat raqam yozing:")
        if key == "url" and not text.lower().startswith(("rtsp://", "rtsps://", "http://", "https://")):
            return self.send(chat, "Manzil rtsp:// bilan boshlanishi kerak:")
        st[key] = text
        st["step"] += 1
        if st["step"] < len(steps):
            return self.send(chat, steps[st["step"]][1])
        self.state[chat] = {"store_id": st["store_id"]}
        if st["brand"] == "auto":
            self.send(chat, "🔍 Registrator qidirilmoqda: markasi va kameralar soni aniqlanadi (1–2 daqiqa)...")
            threading.Thread(target=self._finish_auto, args=(chat, st), daemon=True).start()
            return
        self.send(chat, "⏳ Kameraga ulanmoqda (20 soniyagacha)...")
        threading.Thread(target=self._finish_camera, args=(chat, st), daemon=True).start()

    def _finish_auto(self, chat, st):
        from .discovery import discover
        found = discover(st["host"], st["user"], st["password"], int(st["port"]))
        if not found.channels:
            return self.send(chat, "❌ Registrator topilmadi. Tekshiring:\n"
                                   "• manzil to'g'rimi va do'kon routerida port ochilganmi (554 va ONVIF uchun 80/8000);\n"
                                   "• login va parol to'g'rimi;\n"
                                   "• registrator sozlamalarida RTSP yoki ONVIF yoqilganmi.\n"
                                   f"Qayta urinish: «{BTN_ADD}».")
        tmp = media_dir(self.s) / "frames"
        tmp.mkdir(parents=True, exist_ok=True)
        self.state.setdefault(chat, {"store_id": st["store_id"]})["found"] = dict(found.channels)
        self.send(chat, f"✅ Topildi: {found.method}, {len(found.channels)} ta kamera. Kerakli kameralarni tanlang "
                        f"(odam o'tadigan joylar: javon, kassa, eshik):",
                  {"inline_keyboard": [[{"text": f"➕ Hammasini qo'shish ({len(found.channels)})",
                                         "callback_data": "addall:0"}]]})
        for ch, _ in found.channels:
            p = tmp / f"found_{chat}_{ch}.jpg"
            cv2.imwrite(str(p), found.frames[ch])
            try:
                self.tg.send_photo(chat, p, f"Kamera {ch}",
                                   {"inline_keyboard": [[{"text": f"✅ Kamera {ch} ni qo'shish",
                                                          "callback_data": f"addch:{ch}"}]]})
            except TelegramError as e:
                log.warning("sendPhoto: %s", e)

    def _add_found(self, chat, channels: list[int]):
        st = self.state.get(chat) or {}
        found = st.get("found") or {}
        if not found or not st.get("store_id"):
            return self.send(chat, f"Ro'yxat eskirgan. Qaytadan «{BTN_ADD}» → Avtomatik.")
        for ch in channels:
            url = found.pop(ch, None)
            if not url:
                continue
            cam_id = self.db.add_camera(st["store_id"], f"Kamera {ch}", "rtsp", self.vault.encrypt(url), channel=ch)
            frame = cv2.imread(str(media_dir(self.s) / "frames" / f"found_{chat}_{ch}.jpg"))
            if frame is not None:
                self._send_frame(chat, cam_id, frame, f"✅ «Kamera {ch}» qo'shildi.")

    def _finish_camera(self, chat, st):
        brand = st["brand"]
        if brand == "ezviz":
            if not self.s.ezviz_app_key:
                return self.send(chat, "❌ EZVIZ ulanishi hali sozlanmagan. Sotuvchiga murojaat qiling.")
            row = {"kind": "ezviz", "serial": st["serial"].upper(), "code_enc": self.vault.encrypt(st["code"]),
                   "channel": int(st["channel"]), "url_enc": None}
        else:
            url = st["url"] if brand == "url" else build_rtsp_url(brand, st["host"], st["user"], st["password"],
                                                                  int(st["channel"]), int(st["port"]))
            row = {"kind": "rtsp", "url_enc": self.vault.encrypt(url), "serial": None, "code_enc": None,
                   "channel": int(st.get("channel", 1))}
        if brand == "ezviz":
            try:
                from app.connectors.ezviz import EzvizClient
                EzvizClient(self.s.ezviz_app_key, self.s.ezviz_app_secret, self.s.ezviz_base).add_device(
                    row["serial"], st["code"])
            except Exception as e:  # noqa: BLE001 — already added etc.; the frame test below decides
                log.info("EZVIZ add_device: %s", e)
        try:
            frame = grab_frame(row, self.vault, self.s)
        except Exception as e:  # noqa: BLE001
            hint = mask_url(self.vault.decrypt(row["url_enc"])) if row["url_enc"] else row["serial"]
            return self.send(chat, f"❌ Ulanib bo'lmadi: {e}\nManzil: {hint}\n\n"
                                   f"Tekshiring: IP/port to'g'rimi, registratorda RTSP yoqilganmi, internetdan "
                                   f"kirish uchun routerda port ochilganmi. Qayta urinish: «{BTN_ADD}».")
        cam_id = self.db.add_camera(st["store_id"], st["name"], row["kind"], row["url_enc"], row["serial"],
                                    row["code_enc"], row["channel"])
        self._send_frame(chat, cam_id, frame, f"✅ «{st['name']}» ulandi ({frame.shape[1]}×{frame.shape[0]}).")

    def _send_frame(self, chat, cam_id, frame, text):
        p = media_dir(self.s) / "frames" / f"{cam_id}.jpg"
        p.parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(p), frame)
        b = self.webapp_button("✏️ Zonalarni chizish", "camera", cam_id)
        caption = (text + "\n\nEndi zonalarni chizing: JAVON, KASSA, CHIQISH (eshik) va kassir o'tiradigan joy "
                   "(XODIM). Zonalar chizilgach tahlil avtomatik boshlanadi.")
        if not b:
            caption += "\n\n⚠️ PUBLIC_URL sozlanmagan — zona chizish oynasi ochilmaydi."
        try:
            self.tg.send_photo(chat, p, caption, {"inline_keyboard": [[b]]} if b else None)
        except TelegramError as e:
            log.warning("sendPhoto: %s", e)

    # ------------------------------------------------------------------ test videos
    def on_video(self, msg):
        chat = msg["chat"]["id"]
        if not (self.db.stores_of(chat) or self.s.is_admin(chat)):
            return self.send(chat, "Sinov videosi faqat ro'yxatdan o'tgan do'konlar uchun. Kodni yuboring.")
        f = msg.get("video") or msg.get("document")
        if (f.get("file_size") or 0) > self.s.test_max_mb * 1024 * 1024:
            return self.send(chat, f"❌ Video {self.s.test_max_mb} MB dan katta. Qisqaroq yoki sifatini pasaytirib yuboring.")
        self.send(chat, "⏳ Video yuklanmoqda...")
        tid = self.db.add_test(chat, "")
        dest = media_dir(self.s) / "tests" / f"test_{tid}.mp4"
        try:
            self.tg.download(f["file_id"], dest)
        except Exception as e:  # noqa: BLE001
            self.db.ex("UPDATE tests SET status='failed' WHERE id=?", tid)
            return self.send(chat, f"❌ Videoni yuklab bo'lmadi: {e}")
        self.db.ex("UPDATE tests SET video_path=? WHERE id=?", str(dest), tid)
        cap = cv2.VideoCapture(str(dest))
        n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        cap.set(cv2.CAP_PROP_POS_FRAMES, max(0, n // 10))
        ok, frame = cap.read()
        cap.release()
        if not ok:
            return self.send(chat, "❌ Videoni o'qib bo'lmadi.")
        p = media_dir(self.s) / "frames" / f"test{tid}.jpg"
        p.parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(p), frame)
        b = self.webapp_button("✏️ Zonalarni chizish", "test", tid)
        text = "Video qabul qilindi. Zonalarni chizing — saqlashingiz bilan tahlil boshlanadi."
        try:
            self.tg.send_photo(chat, p, text if b else text + "\n⚠️ PUBLIC_URL sozlanmagan.",
                               {"inline_keyboard": [[b]]} if b else None)
        except TelegramError as e:
            log.warning("sendPhoto: %s", e)
            self.send(chat, text, {"inline_keyboard": [[b]]} if b else None)

    # ------------------------------------------------------------------ callbacks
    def on_callback(self, cq):
        chat = cq["message"]["chat"]["id"]
        data = cq.get("data", "")
        action, _, arg = data.partition(":")
        answer = None
        try:
            if action in ("confirm", "false"):
                answer = self.cb_review(chat, int(arg), action, cq)
            elif action == "newstore":
                pending = self.state.get(chat, {}).get("new_store")
                if not self.s.is_admin(chat) or not pending:
                    answer = "Qaytadan /yangi yozing"
                else:
                    self._create_store(chat, pending, int(arg))
            elif action == "brand":
                if chat not in self.state:
                    store = self.owner_store(chat)
                    if not store:
                        answer = "Avval kodni yuboring"
                        return
                    self.state[chat] = {"store_id": store["id"]}
                self.state[chat].update(brand=arg, step=0)
                self.send(chat, self.WIZARD[arg][0][1])
            elif action == "addch":
                self._add_found(chat, [int(arg)])
            elif action == "addall":
                self._add_found(chat, sorted((self.state.get(chat) or {}).get("found") or {}))
            elif action == "camtest":
                cam = self._own_camera(chat, int(arg))
                if cam:
                    self.send(chat, "⏳ Tekshirilmoqda...")
                    threading.Thread(target=self._retest, args=(chat, cam), daemon=True).start()
                else:
                    answer = "Ruxsat yo'q"
            elif action == "camdel":
                cam = self._own_camera(chat, int(arg))
                if cam:
                    self.db.delete_camera(cam["id"])
                    self.send(chat, f"🗑 «{cam['name']}» o'chirildi.")
                else:
                    answer = "Ruxsat yo'q"
        finally:
            try:
                self.tg.answer_callback(cq["id"], answer)
            except TelegramError:
                pass

    def _own_camera(self, chat, cam_id):
        cam = self.db.camera(cam_id)
        if cam and (self.db.is_owner(chat, cam["store_id"]) or self.s.is_admin(chat)):
            return cam
        return None

    def _retest(self, chat, cam):
        try:
            frame = grab_frame(cam, self.vault, self.s)
            self._send_frame(chat, cam["id"], frame, f"✅ «{cam['name']}» ishlayapti.")
        except Exception as e:  # noqa: BLE001
            self.send(chat, f"❌ «{cam['name']}»ga ulanib bo'lmadi: {e}")

    def cb_review(self, chat, event_id, action, cq):
        e = self.db.event(event_id)
        if not e:
            return "Hodisa topilmadi"
        allowed = (self.s.is_admin(chat) or self.db.is_owner(chat, e["store_id"]) or
                   (e["test_id"] and (self.db.test(e["test_id"]) or {}).get("chat_id") == chat))
        if not allowed:
            return "Ruxsat yo'q"
        status = "confirmed" if action == "confirm" else "false_alarm"
        who = (cq.get("from") or {}).get("username") or str(chat)
        self.db.review(event_id, status, who)
        label = STATUS_LABEL[status]
        try:
            self.tg.call("editMessageReplyMarkup", chat_id=chat, message_id=cq["message"]["message_id"],
                         reply_markup={"inline_keyboard": [[{"text": label, "callback_data": "noop:0"}]]})
        except TelegramError:
            pass
        if status == "false_alarm":
            for a in self.s.admin_ids:
                if a != chat:
                    self.send(a, f"ℹ️ Hodisa #{event_id} (do'kon #{e['store_id']}) yolg'on signal deb belgilandi.")
        return f"#{event_id}: {label}"

    # ------------------------------------------------------------------ admin commands
    def adm_help(self, chat, arg):
        self.send(chat, "Admin buyruqlari:\n"
                        "/yangi Do'kon nomi — yangi do'kon (sinov muddati bilan)\n"
                        "/uzaytir ID OY [SUMMA] — to'lovni qayd etish va obunani uzaytirish\n"
                        "/toxtat ID — to'xtatish · /yoq ID — qayta yoqish\n"
                        "/dokonlar — ro'yxat · /statistika — umumiy\n"
                        "/qoida ID kalit qiymat — do'kon qoidasini o'zgartirish (masalan min_shelf_seconds 2.5)\n"
                        "/ishvaqti ID 08-23 — ish vaqti (yopiq soatlarda tahlil o'chadi, server tejaladi)")

    PERIODS = [(3, "3 kun (sinov)"), (7, "7 kun"), (30, "1 oy"), (90, "3 oy"), (180, "6 oy"), (365, "12 oy")]

    def adm_new(self, chat, arg):
        name, _, days = arg.partition("|")
        name, days = name.strip(), days.strip()
        if not name:
            return self.send(chat, "Foydalanish: /yangi Do'kon nomi\n(yoki darhol muddat bilan: /yangi Do'kon nomi | 30)")
        if days:
            if not days.isdigit() or not 1 <= int(days) <= 3650:
                return self.send(chat, "Muddat kunlarda, 1 dan 3650 gacha raqam bo'lishi kerak. Masalan: /yangi Baraka | 30")
            return self._create_store(chat, name, int(days))
        self.state[chat] = {"new_store": name}
        kb = [[{"text": label, "callback_data": f"newstore:{d}"} for d, label in self.PERIODS[i:i + 3]]
              for i in (0, 3)]
        self.send(chat, f"«{name}» uchun muddatni tanlang yoki kunlar sonini yozing (masalan 45):",
                  {"inline_keyboard": kb})

    def _create_store(self, chat, name: str, days: int):
        self.state.pop(chat, None)
        s = self.db.create_store(name, days)
        if days >= 30:   # a paid period given at creation is recorded as a payment
            self.db.ex("INSERT INTO payments (store_id, months, note, by_chat, created_at) VALUES (?,?,?,?,?)",
                       s["id"], round(days / 30, 2), "yaratishda", chat, time.time())
        kind = "Sinov muddati" if days < 30 else "Obuna"
        self.send(chat, f"✅ Do'kon #{s['id']} «{s['name']}» yaratildi.\n"
                        f"{kind}: {days} kun, {fmt_date(s['paid_until'])} gacha.\n\n"
                        f"Do'kon egasiga yuboring:\n1) Botni oching\n2) Kodni yuboring: {s['code']}")

    def adm_extend(self, chat, arg):
        parts = arg.split()
        if len(parts) < 2 or not parts[0].isdigit():
            return self.send(chat, "Foydalanish: /uzaytir ID OY [SUMMA]  (masalan /uzaytir 3 1 200000)")
        try:
            months = float(parts[1])
            amount = float(parts[2]) if len(parts) > 2 else None
            s = self.db.extend(int(parts[0]), months, amount, chat)
        except (KeyError, ValueError):
            return self.send(chat, "❌ Do'kon topilmadi yoki raqam noto'g'ri")
        self.send(chat, f"✅ #{s['id']} «{s['name']}» — {fmt_date(s['paid_until'])} gacha uzaytirildi.")
        for o in self.db.owner_chats(s["id"]):
            self.send(o, f"✅ To'lov qabul qilindi. Obuna {fmt_date(s['paid_until'])} gacha faol.")

    def cmd_hours(self, chat, arg, msg=None):
        """/ishvaqti 08-23  (owner)  ·  /ishvaqti ID 08-23  (admin)  ·  ... 24  = always on."""
        parts = arg.split()
        if self.s.is_admin(chat) and parts and parts[0].isdigit() and len(parts) == 2:
            store = self.db.store(int(parts[0]))
            value = parts[1]
        else:
            store = self.owner_store(chat)
            value = parts[0] if parts else ""
        if not store:
            return self.send(chat, "Do'kon topilmadi.")
        if not value:
            cur = self.db.rules(store["id"]).get("work_hours") or "24 soat"
            return self.send(chat, f"«{store['name']}» ish vaqti: {cur}\n"
                                   f"O'zgartirish: /ishvaqti 08-23  (doim ishlashi uchun: /ishvaqti 24)\n"
                                   f"Yopiq soatlarda kameralar tahlil qilinmaydi.")
        rules = self.db.rules(store["id"])
        if value in ("24", "0-24", "00-24"):
            rules.pop("work_hours", None)
            text = "24 soat"
        else:
            try:
                parse_hours(value)
            except ValueError as e:
                return self.send(chat, f"❌ {e}")
            rules["work_hours"] = value
            text = value
        self.db.ex("UPDATE stores SET rules_json=? WHERE id=?", json.dumps(rules), store["id"])
        self.send(chat, f"✅ «{store['name']}» ish vaqti: {text}")

    def _set_status(self, chat, arg, status):
        if not arg.isdigit() or not self.db.store(int(arg)):
            return self.send(chat, "❌ Do'kon ID sini yozing")
        self.db.set_status(int(arg), status)
        self.send(chat, f"#{arg}: {'⏸ to‘xtatildi' if status == 'paused' else '▶️ yoqildi'}")

    def adm_list(self, chat, arg):
        stores = self.db.stores()
        if not stores:
            return self.send(chat, "Do'konlar yo'q. /yangi")
        text, chunk = [], []
        for s in stores:
            chunk.append(self.store_line(s))
        while chunk:  # Telegram message limit
            text, chunk = chunk[:30], chunk[30:]
            self.send(chat, "\n".join(text))

    def adm_stats(self, chat, arg):
        stores = self.db.stores()
        active = [s for s in stores if self.db.is_active(s)]
        st = self.db.stats(None, time.time() - 30 * DAY)
        paid = self.db.one("SELECT COALESCE(SUM(amount),0) s FROM payments WHERE created_at>=?", time.time() - 30 * DAY)
        self.send(chat, f"Do'konlar: {len(stores)} (faol {len(active)})\n"
                        f"Kameralar: {self.db.one('SELECT COUNT(*) n FROM cameras')['n']}\n"
                        f"30 kunda signal: {st.get('total', 0)} · tasdiq {st.get('confirmed', 0)} · "
                        f"yolg'on {st.get('false_alarm', 0)}\n30 kunlik tushum: {paid['s']:,.0f}")

    def adm_rule(self, chat, arg):
        from app.behavior import Rules
        parts = arg.split()
        if len(parts) != 3 or not parts[0].isdigit() or parts[1] not in Rules.__dataclass_fields__:
            return self.send(chat, "Foydalanish: /qoida ID kalit qiymat\nKalitlar: " +
                             ", ".join(Rules.__dataclass_fields__))
        rules = self.db.rules(int(parts[0]))
        val = parts[2].lower()
        if isinstance(getattr(Rules(), parts[1]), bool):
            if val not in ("1", "0", "true", "false", "ha", "yoq"):
                return self.send(chat, "Qiymat: 1 (yoqish) yoki 0 (o'chirish)")
            rules[parts[1]] = val in ("1", "true", "ha")
        else:
            try:
                rules[parts[1]] = float(val)
            except ValueError:
                return self.send(chat, "Qiymat raqam bo'lishi kerak")
        self.db.ex("UPDATE stores SET rules_json=? WHERE id=?", json.dumps(rules), int(parts[0]))
        self.send(chat, f"✅ #{parts[0]}: {parts[1]} = {rules[parts[1]]} (tahlil qayta ishga tushadi)")

    # ------------------------------------------------------------------ periodic jobs
    def periodic(self) -> None:
        now = time.time()
        for s in self.db.stores():
            owners = self.db.owner_chats(s["id"])
            left = s["paid_until"] - now
            if s["status"] == "active" and 0 < left < 3 * DAY and s["reminded_for"] != s["paid_until"]:
                for o in owners:
                    self.send(o, f"⏰ Obuna {fmt_date(s['paid_until'])} da tugaydi. Uzaytirish uchun sotuvchiga murojaat qiling.")
                for a in self.s.admin_ids:
                    self.send(a, f"⏰ #{s['id']} «{s['name']}» obunasi {fmt_date(s['paid_until'])} da tugaydi.")
                self.db.ex("UPDATE stores SET reminded_for=? WHERE id=?", s["paid_until"], s["id"])
            if s["paid_until"] and left <= 0 and s["expired_notified_for"] != s["paid_until"]:
                for o in owners:
                    self.send(o, "🔴 Obuna tugadi, tahlil to'xtatildi. Davom ettirish uchun sotuvchiga murojaat qiling.")
                for a in self.s.admin_ids:
                    self.send(a, f"🔴 #{s['id']} «{s['name']}» obunasi tugadi.")
                self.db.ex("UPDATE stores SET expired_notified_for=? WHERE id=?", s["paid_until"], s["id"])
            if not self.db.is_active(s):
                continue
            if not is_open(self.db.rules(s["id"]).get("work_hours")):
                continue                     # closed: cameras are off on purpose
            for c in self.db.cameras(s["id"], enabled_only=True):
                if not has_zones(c):
                    continue
                stale = not c["last_frame_at"] or now - c["last_frame_at"] > 600
                started = now - c["updated_at"] > 600   # give a newly configured camera time to start
                if stale and started and not c["offline_notified"]:
                    for o in owners:
                        self.send(o, f"📵 «{c['name']}» kamerasidan 10 daqiqadan beri tasvir kelmayapti. "
                                     f"Registrator, internet yoki elektrni tekshiring.")
                    self.db.ex("UPDATE cameras SET offline_notified=1 WHERE id=?", c["id"])
                elif not stale and c["offline_notified"]:
                    for o in owners:
                        self.send(o, f"✅ «{c['name']}» kamerasi qayta ishlayapti.")
                    self.db.ex("UPDATE cameras SET offline_notified=0 WHERE id=?", c["id"])

    # ------------------------------------------------------------------ main loop
    def poll_forever(self) -> None:
        log.info("Bot ishga tushdi")
        try:
            self.tg.call("setMyCommands", commands=[{"command": "start", "description": "Boshlash / do'konga ulanish"},
                                                     {"command": "yordam", "description": "Yordam"},
                                                     {"command": "holat", "description": "Obuna va kameralar"}])
        except TelegramError as e:
            log.warning("setMyCommands: %s", e)
        last_periodic = 0.0
        while True:
            try:
                updates = self.tg.call("getUpdates", offset=self.offset, timeout=self.s.poll_timeout,
                                       allowed_updates=["message", "callback_query"])
                for u in updates:
                    self.offset = u["update_id"] + 1
                    try:
                        self.handle(u)
                    except Exception:  # noqa: BLE001
                        log.exception("Update xatosi")
            except Exception as e:  # noqa: BLE001
                log.warning("getUpdates: %s", e)
                time.sleep(5)
            if time.time() - last_periodic > 300:
                last_periodic = time.time()
                try:
                    self.periodic()
                except Exception:  # noqa: BLE001
                    log.exception("Periodik vazifa xatosi")


COMMANDS = {
    "/start": Bot.cmd_start, "/yordam": Bot.cmd_help, "/help": Bot.cmd_help, "/holat": Bot.cmd_status,
    "/kameralar": lambda b, c, a, m: b.cmd_cameras(c), "/kamera": lambda b, c, a, m: b.cmd_add_camera(c),
    "/ishvaqti": Bot.cmd_hours,
}
ADMIN_COMMANDS = {
    "/admin": Bot.adm_help, "/yangi": Bot.adm_new, "/uzaytir": Bot.adm_extend, "/dokonlar": Bot.adm_list,
    "/statistika": Bot.adm_stats, "/qoida": Bot.adm_rule,
    "/toxtat": lambda b, c, a: b._set_status(c, a, "paused"), "/yoq": lambda b, c, a: b._set_status(c, a, "active"),
}


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s bot %(levelname)s %(message)s")
    s = load_settings()
    if not s.bot_token:
        raise SystemExit("TELEGRAM_BOT_TOKEN berilmagan")
    if not s.admin_ids:
        log.warning("ADMIN_CHAT_IDS berilmagan — botga /start yozing, chat ID ni .env ga qo'shing")
    Bot(s).poll_forever()


if __name__ == "__main__":
    main()
