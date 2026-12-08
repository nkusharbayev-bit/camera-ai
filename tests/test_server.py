import hashlib
import hmac
import json
import time
from pathlib import Path
from urllib.parse import urlencode

import cv2
import httpx
import numpy as np
import pytest
from fastapi.testclient import TestClient

from server.alerts import AlertSender
from server.bot import Bot
from server.crypto import Vault
from server.db import DAY, Database
from server.settings import Settings
from server.sources import build_rtsp_url, mask_url
from server.telegram import Telegram
from server.webapp import create_app, verify_init_data
from server.worker import Supervisor

ADMIN, OWNER, STRANGER = 100, 200, 300
TOKEN = "123:TEST"


class FakeTG:
    """Records Telegram Bot API calls."""

    def __init__(self):
        self.calls = []

    def handler(self, req: httpx.Request):
        method = req.url.path.rsplit("/", 1)[-1]
        ctype = req.headers.get("content-type", "")
        body = json.loads(req.content) if ctype.startswith("application/json") else {"_multipart": True}
        self.calls.append((method, body))
        result = {"message_id": len(self.calls)} if method.startswith("send") else True
        return httpx.Response(200, json={"ok": True, "result": result})

    def texts(self, chat=None):
        return [b.get("text", "") for m, b in self.calls if m == "sendMessage" and (chat is None or b["chat_id"] == chat)]

    def methods(self):
        return [m for m, _ in self.calls]


@pytest.fixture
def env(tmp_path):
    s = Settings(bot_token=TOKEN, admin_ids={ADMIN}, secret_key="x" * 32, public_url="https://1-2-3-4.sslip.io",
                 data_dir=tmp_path, trial_days=3)
    fake = FakeTG()
    tg = Telegram(TOKEN, client=httpx.Client(transport=httpx.MockTransport(fake.handler)))
    db = Database(s.db_path)
    bot = Bot(s, db, tg)
    return s, db, bot, fake


def msg(chat, text, **extra):
    return {"message": {"chat": {"id": chat}, "from": {"id": chat, "first_name": "Ali"}, "text": text, **extra}}


def test_admin_creates_store_owner_joins_and_pays(env):
    s, db, bot, fake = env
    bot.handle(msg(ADMIN, "/yangi Baraka market | 3"))
    store = db.stores()[0]
    assert store["code"] in fake.texts(ADMIN)[-1] and db.is_active(store)

    bot.handle(msg(STRANGER, "/yangi Hack"))                      # non-admin cannot create stores
    assert len(db.stores()) == 1

    bot.handle(msg(OWNER, "/start WRONG1"))
    assert "noto'g'ri" in fake.texts(OWNER)[-1]
    bot.handle(msg(OWNER, store["code"]))                         # plain code also works
    assert db.is_owner(OWNER, store["id"])
    assert any("ulandi" in t for t in fake.texts(ADMIN))

    before = db.store(store["id"])["paid_until"]
    bot.handle(msg(ADMIN, f"/uzaytir {store['id']} 1 200000"))
    assert db.store(store["id"])["paid_until"] == pytest.approx(before + 30 * DAY, abs=5)
    assert any("To'lov qabul" in t for t in fake.texts(OWNER))

    bot.handle(msg(ADMIN, f"/toxtat {store['id']}"))
    assert not db.is_active(db.store(store["id"]))
    bot.handle(msg(ADMIN, f"/yoq {store['id']}"))
    assert db.is_active(db.store(store["id"]))


def test_camera_wizard_rtsp(env, monkeypatch):
    s, db, bot, fake = env
    st = db.create_store("D", 3)
    db.add_owner(st["id"], OWNER)
    frames = []
    monkeypatch.setattr("server.bot.grab_frame",
                        lambda cam, vault, settings: frames.append(vault.decrypt(cam["url_enc"])) or
                        np.full((360, 640, 3), 120, np.uint8))
    monkeypatch.setattr("threading.Thread.start", lambda self: self.run())  # run wizard thread inline
    bot.handle(msg(OWNER, "➕ Kamera qo'shish"))
    bot.handle({"callback_query": {"id": "1", "data": "brand:hikvision", "from": {"id": OWNER},
                                   "message": {"message_id": 1, "chat": {"id": OWNER}}}})
    for answer in ["192.168.1.64", "554", "admin", "p@ss:1", "2", "Kassa"]:
        bot.handle(msg(OWNER, answer))
    cams = db.cameras(st["id"])
    assert len(cams) == 1 and cams[0]["name"] == "Kassa"
    assert "p@ss" not in cams[0]["url_enc"]                       # stored encrypted
    assert frames == ["rtsp://admin:p%40ss%3A1@192.168.1.64:554/Streaming/Channels/202"]
    assert "sendPhoto" in fake.methods()                           # frame + zone button sent
    assert Path(s.data_dir, "media", "frames", f"{cams[0]['id']}.jpg").exists()


def test_review_permissions(env):
    s, db, bot, fake = env
    st = db.create_store("D", 3)
    db.add_owner(st["id"], OWNER)
    eid = db.ex("INSERT INTO events (store_id, created_at, severity, reason) VALUES (?,?,?,?)", st["id"], time.time(),
                "medium", "r")

    def cb(chat, data):
        bot.handle({"callback_query": {"id": "c", "data": data, "from": {"id": chat, "username": "u"},
                                       "message": {"message_id": 5, "chat": {"id": chat}}}})

    cb(STRANGER, f"confirm:{eid}")
    assert db.event(eid)["status"] == "new"
    cb(OWNER, f"false:{eid}")
    assert db.event(eid)["status"] == "false_alarm"
    assert any("yolg'on signal" in t for t in fake.texts(ADMIN))


def test_periodic_reminders_and_offline(env):
    s, db, bot, fake = env
    st = db.create_store("D", 2)                                   # expires in 2 days -> reminder
    db.add_owner(st["id"], OWNER)
    cid = db.add_camera(st["id"], "Eshik", "rtsp", "x")
    db.set_zones(cid, {"zones": [{"name": "e", "kind": "exit", "points": [[0, 0], [1, 0], [1, 1]]}]})
    db.ex("UPDATE cameras SET updated_at=? WHERE id=?", time.time() - 3600, cid)
    bot.periodic()
    texts = fake.texts(OWNER)
    assert any("tugaydi" in t for t in texts) and any("tasvir kelmayapti" in t for t in texts)
    n = len(fake.calls)
    bot.periodic()                                                 # no duplicate notifications
    assert len(fake.calls) == n
    db.heartbeat(cid, 5.0)
    bot.periodic()
    assert any("qayta ishlayapti" in t for t in fake.texts(OWNER))
    db.ex("UPDATE stores SET paid_until=? WHERE id=?", time.time() - 10, st["id"])
    bot.periodic()
    assert any("Obuna tugadi" in t for t in fake.texts(OWNER))


def _init_data(user_id, token=TOKEN, auth=None):
    data = {"auth_date": str(int(auth or time.time())), "query_id": "q", "user": json.dumps({"id": user_id})}
    check = "\n".join(f"{k}={v}" for k, v in sorted(data.items()))
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    data["hash"] = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    return urlencode(data)


def test_init_data_verification():
    assert verify_init_data(_init_data(7), TOKEN)["id"] == 7
    with pytest.raises(ValueError):
        verify_init_data(_init_data(7, token="other:token"), TOKEN)
    with pytest.raises(ValueError):
        verify_init_data(_init_data(7, auth=time.time() - 3 * DAY), TOKEN)


def test_webapp_zones_access_control(env):
    s, db, bot, fake = env
    st = db.create_store("D", 3)
    db.add_owner(st["id"], OWNER)
    cid = db.add_camera(st["id"], "Kassa", "rtsp", "x")
    frame = Path(s.data_dir, "media", "frames", f"{cid}.jpg")
    frame.parent.mkdir(parents=True)
    cv2.imwrite(str(frame), np.zeros((10, 10, 3), np.uint8))
    client = TestClient(create_app(s, db, bot.tg))
    zones = {"zones": [{"name": "Chiqish", "kind": "exit", "points": [[0, 0], [5, 0], [5, 5]]}]}

    assert client.get(f"/api/camera/{cid}").status_code == 401
    assert client.get(f"/api/camera/{cid}", headers={"X-Init-Data": _init_data(STRANGER)}).status_code == 404
    h = {"X-Init-Data": _init_data(OWNER)}
    assert client.get(f"/api/camera/{cid}", headers=h).json()["has_frame"] is True
    assert client.get(f"/api/camera/{cid}/frame", headers=h).status_code == 200
    assert client.put(f"/api/camera/{cid}/zones", headers=h, json=zones).status_code == 200
    assert json.loads(db.camera(cid)["zones_json"])["zones"][0]["kind"] == "exit"
    bad = {"zones": [{"name": "x", "kind": "toilet", "points": [[0, 0], [5, 0], [5, 5]]}]}
    assert client.put(f"/api/camera/{cid}/zones", headers=h, json=bad).status_code == 400
    assert client.get("/app").status_code == 200

    tid = db.add_test(OWNER, "/nonexistent.mp4")
    r = client.put(f"/api/test/{tid}/zones", headers=h, json=zones)
    assert r.status_code == 400                                    # test needs shelf + exit
    zones["zones"].append({"name": "J", "kind": "shelf", "points": [[6, 6], [9, 6], [9, 9]]})
    assert client.put(f"/api/test/{tid}/zones", headers=h, json=zones).status_code == 200
    assert db.test(tid)["status"] == "queued"


def test_vault_roundtrip_and_url_helpers():
    v = Vault("a-very-long-secret-key")
    tok = v.encrypt("rtsp://admin:pw!@1.2.3.4")          # '!' and '@' never occur in a Fernet token
    assert "pw!" not in tok and "@" not in tok and v.decrypt(tok) == "rtsp://admin:pw!@1.2.3.4"
    with pytest.raises(ValueError):
        Vault("another-long-secret-key").decrypt(tok)
    assert mask_url("rtsp://admin:pw@1.2.3.4:554/x") == "rtsp://admin:***@1.2.3.4:554/x"
    assert build_rtsp_url("dahua", "h", "u", "p", 3) == "rtsp://u:p@h:554/cam/realmonitor?channel=3&subtype=1"


def test_alert_sender_sends_and_deletes_media(env, tmp_path):
    s, db, bot, fake = env
    door, shelf, clip = tmp_path / "d.jpg", tmp_path / "s.jpg", tmp_path / "c.mp4"
    cv2.imwrite(str(door), np.zeros((100, 80, 3), np.uint8))
    cv2.imwrite(str(shelf), np.zeros((100, 80, 3), np.uint8))
    w = cv2.VideoWriter(str(clip), cv2.VideoWriter_fourcc(*"mp4v"), 5, (80, 100))
    for _ in range(5):
        w.write(np.zeros((100, 80, 3), np.uint8))
    w.release()
    ev = {"id": 9, "created_at": time.time(), "severity": "high", "reason": "r", "shelf_seconds": 5,
          "checkout_seconds": 0, "snapshot_path": str(door), "shelf_snapshot_path": str(shelf), "shelf_camera": "J"}
    sender = AlertSender(bot.tg, lambda: [OWNER, ADMIN], "D")
    sender.send_photo(ev, "Eshik")
    sender.send_clip({**ev, "clip_path": str(clip)}, "Eshik")
    sender.wait(30)
    assert fake.methods().count("sendPhoto") == 2 and fake.methods().count("sendVideo") == 2
    assert not door.exists() and not shelf.exists() and not clip.exists()   # privacy: deleted after sending


class _FakeProc:
    started = []

    def __init__(self, target, args, **kw):
        self.args, self.alive = args, False

    def start(self):
        self.alive = True
        _FakeProc.started.append(self.args)

    def is_alive(self):
        return self.alive

    def terminate(self):
        self.alive = False

    def join(self, t=None):
        pass

    def kill(self):
        self.alive = False


class _Ctx:
    Process = _FakeProc


def test_supervisor_runs_only_paid_stores_with_zones(env):
    s, db, bot, fake = env
    _FakeProc.started = []
    sup = Supervisor(s, ctx=_Ctx())
    st = db.create_store("D", 3)
    cid = db.add_camera(st["id"], "Eshik", "rtsp", "x")
    sup.tick()
    assert sup.procs == {}                                         # no zones yet
    db.set_zones(cid, {"zones": [{"name": "e", "kind": "exit", "points": [[0, 0], [1, 0], [1, 1]]}]})
    sup.tick()
    assert list(sup.procs) == [st["id"]]
    p = sup.procs[st["id"]][0]
    db.ex("UPDATE stores SET paid_until=? WHERE id=?", time.time() - 1, st["id"])   # subscription ended
    sup.tick()
    assert sup.procs == {} and not p.is_alive()
    db.extend(st["id"], 1)
    sup.tick()
    assert st["id"] in sup.procs
    db.set_zones(cid, {"zones": [{"name": "e2", "kind": "exit", "points": [[0, 0], [2, 0], [2, 2]]}]})
    old = sup.procs[st["id"]][0]
    sup.tick()                                                     # zones changed -> restarted
    assert not old.is_alive() and sup.procs[st["id"]][0].is_alive()


def test_expire_tests_deletes_old_videos(env, tmp_path):
    from server.worker import TEST_KEEP_SECONDS, expire_tests
    s, db, bot, fake = env
    v_old, v_new = tmp_path / "old.mp4", tmp_path / "new.mp4"
    v_old.write_bytes(b"x")
    v_new.write_bytes(b"x")
    old = db.add_test(OWNER, str(v_old))
    new = db.add_test(OWNER, str(v_new))
    db.ex("UPDATE tests SET created_at=?, status='done' WHERE id=?", time.time() - TEST_KEEP_SECONDS - 10, old)
    assert expire_tests(db) == 1
    assert not v_old.exists() and v_new.exists()
    assert db.test(old)["status"] == "expired"
    client = TestClient(create_app(s, db, bot.tg))
    zones = {"zones": [{"name": "J", "kind": "shelf", "points": [[0, 0], [5, 0], [5, 5]]},
                       {"name": "C", "kind": "exit", "points": [[6, 6], [9, 6], [9, 9]]}]}
    r = client.put(f"/api/test/{old}/zones", headers={"X-Init-Data": _init_data(OWNER)}, json=zones)
    assert r.status_code == 410


def test_summary_explains_missing_alerts():
    from app.behavior import BehaviorAnalyzer, Rules, TrackState
    from server.worker import summarize
    a = BehaviorAnalyzer(rules=Rules())
    _, lines = summarize(a, 0)
    assert "odam topmadi" in lines[-1]
    a.tracks[1] = TrackState(1, 0, 10, path=["exit"])
    _, lines = summarize(a, 0)
    assert "JAVON zonasiga kirmadi" in lines[-1]
    a.tracks[1] = TrackState(1, 0, 10, shelf_seconds=5, path=["shelf"])
    stats, lines = summarize(a, 0)
    assert "CHIQISH" in lines[-1] and stats["shelf_long"] == 1
    a.tracks[2] = TrackState(2, 0, 10, is_staff=True)
    stats, _ = summarize(a, 1)
    assert stats["people"] == 1 and stats["staff"] == 1


def test_store_zone_summary_across_cameras(env):
    s, db, bot, fake = env
    st = db.create_store("D", 3)
    db.add_owner(st["id"], OWNER)
    z = lambda kind: {"zones": [{"name": kind, "kind": kind, "points": [[0, 0], [5, 0], [5, 5]]}]}  # noqa: E731
    shelf_cam = db.add_camera(st["id"], "Javon kamera", "rtsp", "x")
    door_cam = db.add_camera(st["id"], "Eshik kamera", "rtsp", "x")
    till_cam = db.add_camera(st["id"], "Kassa kamera", "rtsp", "x")
    db.set_zones(shelf_cam, z("shelf"))
    client = TestClient(create_app(s, db, bot.tg))
    h = {"X-Init-Data": _init_data(OWNER)}

    # door camera only has an exit zone - that's fine, other cameras cover the rest
    info = client.get(f"/api/camera/{door_cam}", headers=h).json()
    assert info["store"]["other_cameras"]["shelf"] == ["Javon kamera"]
    r = client.put(f"/api/camera/{door_cam}/zones", headers=h, json=z("exit")).json()
    assert "Kassa" in r["warning"] and "Chiqish" not in r["warning"] and "Javon (" not in r["warning"]

    till = {"zones": z("checkout")["zones"] + z("staff")["zones"]}
    r = client.put(f"/api/camera/{till_cam}/zones", headers=h, json=till).json()
    assert r["warning"] is None                                    # store now complete

    bot.handle(msg(OWNER, "/holat"))
    text = fake.texts(OWNER)[-1]
    assert "✅ Javon (Javon kamera)" in text and "✅ Chiqish (Eshik kamera)" in text and "💡" not in text


def test_new_store_asks_for_period(env):
    s, db, bot, fake = env
    bot.handle(msg(ADMIN, "/yangi Baraka market"))
    assert db.stores() == [] and "muddatni tanlang" in fake.texts(ADMIN)[-1]
    bot.handle({"callback_query": {"id": "c", "data": "newstore:90", "from": {"id": ADMIN},
                                   "message": {"message_id": 3, "chat": {"id": ADMIN}}}})
    st = db.stores()[0]
    assert st["name"] == "Baraka market"
    assert st["paid_until"] == pytest.approx(time.time() + 90 * DAY, abs=10)
    assert db.one("SELECT months FROM payments WHERE store_id=?", st["id"])["months"] == 3

    bot.handle(msg(ADMIN, "/yangi Ikkinchi"))
    bot.handle(msg(ADMIN, "45"))                                   # typed number of days
    st2 = db.stores()[1]
    assert st2["paid_until"] == pytest.approx(time.time() + 45 * DAY, abs=10)

    bot.handle(msg(ADMIN, "/yangi Uchinchi | 7"))                  # one-line form
    st3 = db.stores()[2]
    assert st3["paid_until"] == pytest.approx(time.time() + 7 * DAY, abs=10)
    assert db.one("SELECT COUNT(*) n FROM payments WHERE store_id=?", st3["id"])["n"] == 0   # trial is not a payment


def test_work_hours_parsing_and_bot():
    from datetime import datetime
    from server.hours import TZ, is_open, parse_hours
    assert parse_hours("08-23") == (480, 1380) and parse_hours("8:30-22:00") == (510, 1320)
    with pytest.raises(ValueError):
        parse_hours("25-30")
    at = lambda h, m=0: datetime(2026, 12, 8, h, m, tzinfo=TZ)  # noqa: E731
    assert is_open("08-23", at(12)) and not is_open("08-23", at(23, 30)) and not is_open("08-23", at(7, 59))
    assert is_open("20-06", at(2)) and not is_open("20-06", at(12))      # overnight shop
    assert is_open(None, at(3))                                          # not set = 24/7


def test_ishvaqti_command_and_no_offline_alarm_when_closed(env, monkeypatch):
    s, db, bot, fake = env
    st = db.create_store("D", 30)
    db.add_owner(st["id"], OWNER)
    bot.handle(msg(OWNER, "/ishvaqti 08-23"))
    assert db.rules(st["id"])["work_hours"] == "08-23"
    bot.handle(msg(OWNER, "/ishvaqti 99-1"))
    assert "❌" in fake.texts(OWNER)[-1] and db.rules(st["id"])["work_hours"] == "08-23"
    cid = db.add_camera(st["id"], "Eshik", "rtsp", "x")
    db.set_zones(cid, {"zones": [{"name": "e", "kind": "exit", "points": [[0, 0], [1, 0], [1, 1]]}]})
    db.ex("UPDATE cameras SET updated_at=? WHERE id=?", time.time() - 3600, cid)
    monkeypatch.setattr("server.bot.is_open", lambda h: False)          # shop closed now
    bot.periodic()
    assert not any("tasvir kelmayapti" in t for t in fake.texts(OWNER))
    bot.handle(msg(OWNER, "/ishvaqti 24"))
    assert "work_hours" not in db.rules(st["id"])


def test_auto_discovery_wizard(env, monkeypatch):
    from server.discovery import Found
    s, db, bot, fake = env
    st = db.create_store("D", 3)
    db.add_owner(st["id"], OWNER)
    frame = np.full((360, 640, 3), 90, np.uint8)
    calls = []

    def fake_discover(host, user, password, port):
        calls.append((host, user, password, port))
        return Found("Hikvision", [(1, "rtsp://a:b@h:554/Streaming/Channels/102"),
                                   (2, "rtsp://a:b@h:554/Streaming/Channels/202")], {1: frame, 2: frame})
    monkeypatch.setattr("server.discovery.discover", fake_discover)
    monkeypatch.setattr("threading.Thread.start", lambda self: self.run())
    bot.handle(msg(OWNER, "➕ Kamera qo'shish"))
    bot.handle({"callback_query": {"id": "1", "data": "brand:auto", "from": {"id": OWNER},
                                   "message": {"message_id": 1, "chat": {"id": OWNER}}}})
    for answer in ["shop.ddns.net", "554", "admin", "secret"]:
        bot.handle(msg(OWNER, answer))
    assert calls == [("shop.ddns.net", "admin", "secret", 554)]
    assert any("Topildi: Hikvision, 2 ta kamera" in t for t in fake.texts(OWNER))
    bot.handle({"callback_query": {"id": "2", "data": "addch:2", "from": {"id": OWNER},
                                   "message": {"message_id": 2, "chat": {"id": OWNER}}}})
    cams = db.cameras(st["id"])
    assert [c["name"] for c in cams] == ["Kamera 2"]
    bot.handle({"callback_query": {"id": "3", "data": "addall:0", "from": {"id": OWNER},
                                   "message": {"message_id": 3, "chat": {"id": OWNER}}}})
    assert sorted(c["name"] for c in db.cameras(st["id"])) == ["Kamera 1", "Kamera 2"]   # no duplicate of 2
    assert bot.vault.decrypt(db.cameras(st["id"])[0]["url_enc"]).startswith("rtsp://")
