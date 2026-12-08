"""End-to-end check of the whole service on this machine, with a fake Telegram.

Starts: fake Telegram, bot, worker and Mini App web server as separate processes, then plays
the full story: admin creates a store -> owner joins with the code -> owner uploads a video ->
draws zones in the Mini App -> worker analyses it -> alerts arrive in Telegram.
Optionally also runs the video as a live "camera" of the store (real-time) and checks that
analysis stops when the subscription ends.

    python scripts/e2e_local.py --video shop.mp4 --zones zones.json [--live]
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.parse import urlencode

import httpx

ROOT = Path(__file__).resolve().parent.parent
TOKEN, ADMIN, OWNER = "123456:E2E", 100, 200
TG, WEB = "http://127.0.0.1:18081", "http://127.0.0.1:18082"


def init_data(uid: int) -> str:
    d = {"auth_date": str(int(time.time())), "user": json.dumps({"id": uid})}
    secret = hmac.new(b"WebAppData", TOKEN.encode(), hashlib.sha256).digest()
    d["hash"] = hmac.new(secret, "\n".join(f"{k}={v}" for k, v in sorted(d.items())).encode(),
                         hashlib.sha256).hexdigest()
    return urlencode(d)


def calls(method: str | None = None, chat: int | None = None) -> list[dict]:
    out = httpx.get(f"{TG}/_calls").json()
    return [c for c in out if (method is None or c["method"] == method)
            and (chat is None or str(c["body"].get("chat_id")) == str(chat))]


def push(update: dict) -> None:
    httpx.post(f"{TG}/_push", json=update)


def msg(chat: int, text: str, **extra) -> dict:
    return {"message": {"message_id": 1, "chat": {"id": chat}, "from": {"id": chat, "first_name": "E2E"},
                        "text": text, **extra}}


def wait_for(pred, timeout: float, what: str):
    end = time.time() + timeout
    while time.time() < end:
        r = pred()
        if r:
            return r
        time.sleep(0.5)
    raise SystemExit(f"❌ Kutilgan narsa bo'lmadi: {what}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--zones", required=True, help="JSON {zones:[...]} in video pixel coordinates")
    ap.add_argument("--expect", type=int, default=None, help="expected number of alerts")
    ap.add_argument("--live", action="store_true", help="also run the video as a live store camera")
    ap.add_argument("--imgsz", default="1280")
    args = ap.parse_args()
    zones = json.loads(Path(args.zones).read_text())
    data = Path(tempfile.mkdtemp(prefix="e2e_"))
    env = {**os.environ, "TELEGRAM_BOT_TOKEN": TOKEN, "ADMIN_CHAT_IDS": str(ADMIN), "SECRET_KEY": "e2e-secret-key-123456",
           "PUBLIC_URL": "https://e2e.example", "TELEGRAM_API": TG, "DATA_DIR": str(data), "POLL_TIMEOUT": "1",
           "CAMERA_IMGSZ": args.imgsz, "PYTHONPATH": str(ROOT)}
    py = sys.executable
    procs = [subprocess.Popen([py, str(ROOT / "scripts/fake_telegram.py")], env=env)]
    time.sleep(2)
    procs += [subprocess.Popen([py, "-m", "server.bot"], env=env, cwd=ROOT),
              subprocess.Popen([py, "-m", "server.worker"], env=env, cwd=ROOT),
              subprocess.Popen([py, "-m", "uvicorn", "server.webapp:create_app", "--factory", "--port", "18082",
                                "--log-level", "warning"], env=env, cwd=ROOT)]
    ok = True
    try:
        wait_for(lambda: httpx.get(f"{WEB}/healthz").status_code == 200 if _up(WEB) else False, 30, "web server")
        print("1) Admin do'kon yaratadi")
        push(msg(ADMIN, "/yangi Sinov do'koni | 3"))
        text = wait_for(lambda: [c for c in calls("sendMessage", ADMIN) if "yaratildi" in c["body"]["text"]], 20,
                        "do'kon yaratildi")[0]["body"]["text"]
        code = text.strip().split()[-1]
        print(f"   kod: {code}")

        print("2) Egasi kod bilan ulanadi")
        push(msg(OWNER, code))
        wait_for(lambda: [c for c in calls("sendMessage", OWNER) if "ulandingiz" in c["body"]["text"]], 20, "ulanish")

        print("3) Egasi video yuboradi")
        httpx.post(f"{TG}/_file/vid1", json={"path": str(Path(args.video).resolve())})
        push(msg(OWNER, "", video={"file_id": "vid1", "file_size": Path(args.video).stat().st_size}))
        photo = wait_for(lambda: calls("sendPhoto", OWNER), 60, "kadr + zona tugmasi")[0]
        markup = json.loads(photo["body"]["reply_markup"])
        url = markup["inline_keyboard"][0][0]["web_app"]["url"]
        tid = int(url.split("id=")[1])
        print(f"   Mini App: {url}")

        print("4) Mini App'da zonalar saqlanadi")
        h = {"X-Init-Data": init_data(OWNER)}
        assert httpx.get(f"{WEB}/api/test/{tid}", headers=h).json()["has_frame"]
        assert httpx.get(f"{WEB}/api/test/{tid}", headers={"X-Init-Data": init_data(999)}).status_code == 404
        r = httpx.put(f"{WEB}/api/test/{tid}/zones", headers=h, json=zones)
        assert r.status_code == 200, r.text

        print("5) Worker tahlil qiladi (bir necha daqiqa)...")
        t0 = time.time()
        summary = wait_for(lambda: [c for c in calls("sendMessage", OWNER) if "Tahlil tugadi" in c["body"]["text"]
                                    or "tahlil qilib bo'lmadi" in c["body"]["text"]], 900, "tahlil natijasi")
        print(f"   {time.time() - t0:.0f} s. Bot javobi:\n   " + summary[0]["body"]["text"].replace("\n", "\n   "))
        n_photo = len([c for c in calls("sendPhoto", OWNER) if "Shubhali holat" in (c["body"].get("caption") or "")])
        n_video = len(calls("sendVideo", OWNER))
        ai_view = [c for c in calls("sendVideo", OWNER) if "AI ko'rinishi" in (c["body"].get("caption") or "")]
        print(f"   Telegram'ga: {n_photo} ta signal rasmi, {n_video} ta video (AI ko'rinishi: {len(ai_view)})")
        ok &= len(ai_view) == 1
        rerun_btn = "qayta tahlil" in json.dumps(summary[0]["body"].get("reply_markup") or {}, ensure_ascii=False)
        print(f"   Qayta tahlil tugmasi: {'✅' if rerun_btn else '❌'}")
        ok &= rerun_btn

        print("5b) Zonalar o'zgartirilib qayta tahlil (videoni qayta yuklamasdan)")
        n_before = len([c for c in calls("sendMessage", OWNER) if "Tahlil tugadi" in c["body"]["text"]])
        r = httpx.put(f"{WEB}/api/test/{tid}/zones", headers=h, json=zones)
        assert r.status_code == 200, r.text
        wait_for(lambda: len([c for c in calls("sendMessage", OWNER) if "Tahlil tugadi" in c["body"]["text"]]) > n_before,
                 900, "qayta tahlil natijasi")
        second = [c for c in calls("sendMessage", OWNER) if "Tahlil tugadi" in c["body"]["text"]][-1]["body"]["text"]
        print("   " + second.splitlines()[0])
        if args.expect is not None and n_photo != args.expect:
            ok = False
            print(f"   ❌ {args.expect} ta kutilgan edi")
        leftover = [p for p in (data / "media").rglob("*.mp4") if p.name != f"test_{tid}.mp4"]
        leftover += list((data / "media" / "snapshots").glob("*.jpg"))
        print(f"   Serverda qolgan media fayllar (sinov videosidan tashqari): {len(leftover)} (0 bo'lishi kerak)")
        ok &= not leftover

        if args.live:
            print("6) Video do'kon kamerasi sifatida jonli ishga tushiriladi")
            sys.path.insert(0, str(ROOT))
            os.environ.update(env)
            from server.crypto import Vault
            from server.db import Database
            db = Database(data / "camera_ai.db")
            store = db.stores()[0]
            live_copy = data / "live.mp4"
            shutil.copy(args.video, live_copy)
            cid = db.add_camera(store["id"], "Telefon kamera", "file", Vault(env["SECRET_KEY"]).encrypt(str(live_copy)))
            before = len(calls("sendPhoto", OWNER))
            db.set_zones(cid, zones)
            wait_for(lambda: (db.camera(cid) or {}).get("last_frame_at"), 90, "kameradan kadr (heartbeat)")
            print(f"   kamera onlayn, fps={db.camera(cid)['fps']}")
            wait_for(lambda: len(calls("sendPhoto", OWNER)) > before, 150, "jonli signal")
            print(f"   ✅ jonli signal keldi: {len(calls('sendPhoto', OWNER)) - before} ta")
            print("7) Obuna tugaydi -> tahlil to'xtashi kerak")
            db.ex("UPDATE stores SET paid_until=? WHERE id=?", time.time() - 1, store["id"])
            time.sleep(45)
            last = db.camera(cid)["last_frame_at"]
            time.sleep(25)
            stopped = db.camera(cid)["last_frame_at"] == last
            print("   " + ("✅ tahlil to'xtadi" if stopped else "❌ tahlil hali ishlayapti"))
            ok &= stopped
    finally:
        for p in procs:
            p.terminate()
        for p in procs:
            try:
                p.wait(10)
            except subprocess.TimeoutExpired:
                p.kill()
    print("\nNATIJA: " + ("✅ hammasi ishladi" if ok else "❌ muammo bor"))
    sys.exit(0 if ok else 1)


def _up(url: str) -> bool:
    try:
        httpx.get(f"{url}/healthz", timeout=1)
        return True
    except httpx.HTTPError:
        return False


if __name__ == "__main__":
    main()
