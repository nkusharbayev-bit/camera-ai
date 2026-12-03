"""SQLite database for the multi-store service. Safe to use from several processes (WAL)."""
from __future__ import annotations

import json
import secrets
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any, Optional

SCHEMA = """
PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS stores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    code TEXT UNIQUE NOT NULL,              -- activation code the owner sends to the bot
    paid_until REAL NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'active',  -- active | paused (paused by admin)
    rules_json TEXT,
    created_at REAL NOT NULL,
    reminded_for REAL,                      -- paid_until value we already sent a reminder for
    expired_notified_for REAL
);
CREATE TABLE IF NOT EXISTS owners (
    chat_id INTEGER NOT NULL,
    store_id INTEGER NOT NULL REFERENCES stores(id) ON DELETE CASCADE,
    name TEXT,
    added_at REAL NOT NULL,
    PRIMARY KEY (chat_id, store_id)
);
CREATE TABLE IF NOT EXISTS cameras (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    store_id INTEGER NOT NULL REFERENCES stores(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    kind TEXT NOT NULL,                     -- rtsp | ezviz | file
    url_enc TEXT,                           -- rtsp url (contains password) - encrypted
    serial TEXT, code_enc TEXT, channel INTEGER DEFAULT 1,
    zones_json TEXT,
    enabled INTEGER NOT NULL DEFAULT 1,
    last_frame_at REAL, fps REAL, last_error TEXT,
    offline_notified INTEGER NOT NULL DEFAULT 0,
    created_at REAL NOT NULL, updated_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    store_id INTEGER NOT NULL REFERENCES stores(id) ON DELETE CASCADE,
    months REAL NOT NULL, amount REAL, note TEXT,
    by_chat INTEGER, created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    store_id INTEGER NOT NULL,
    camera_id TEXT,
    track_id INTEGER,
    created_at REAL NOT NULL,
    video_ts REAL,
    severity TEXT, reason TEXT,
    shelf_seconds REAL, checkout_seconds REAL, concealed INTEGER,
    snapshot_path TEXT, shelf_snapshot_path TEXT, shelf_camera TEXT, clip_path TEXT, cameras TEXT,
    status TEXT NOT NULL DEFAULT 'new',     -- new | confirmed | false_alarm
    reviewed_by TEXT, reviewed_at REAL,
    test_id INTEGER
);
CREATE TABLE IF NOT EXISTS tests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    chat_id INTEGER NOT NULL,
    video_path TEXT NOT NULL,
    zones_json TEXT,
    status TEXT NOT NULL DEFAULT 'waiting_zones',   -- waiting_zones | queued | running | done | failed
    result_json TEXT,
    created_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_events_store ON events(store_id, id);
"""

DAY = 86400.0
MONTH = 30 * DAY


class Database:
    def __init__(self, path: str | Path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.path = str(path)
        self._local = threading.local()
        self.conn.executescript(SCHEMA)

    # one connection per thread
    @property
    def conn(self) -> sqlite3.Connection:
        c = getattr(self._local, "conn", None)
        if c is None:
            c = sqlite3.connect(self.path, timeout=30, isolation_level=None)
            c.row_factory = sqlite3.Row
            c.execute("PRAGMA foreign_keys=ON")
            c.execute("PRAGMA busy_timeout=30000")
            self._local.conn = c
        return c

    def _tx(self):
        return _Tx(self.conn)

    def q(self, sql: str, *args) -> list[dict]:
        return [dict(r) for r in self.conn.execute(sql, args).fetchall()]

    def one(self, sql: str, *args) -> Optional[dict]:
        r = self.conn.execute(sql, args).fetchone()
        return dict(r) if r else None

    def ex(self, sql: str, *args) -> int:
        with self._tx() as c:
            cur = c.execute(sql, args)
            return cur.lastrowid if sql.lstrip().upper().startswith("INSERT") else cur.rowcount

    # ---------------- stores ----------------
    def create_store(self, name: str, trial_days: float = 0) -> dict:
        now = time.time()
        for _ in range(10):
            code = "".join(secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(6))
            if not self.one("SELECT 1 FROM stores WHERE code=?", code):
                break
        sid = self.ex("INSERT INTO stores (name, code, paid_until, created_at) VALUES (?,?,?,?)",
                      name, code, now + trial_days * DAY if trial_days else 0, now)
        return self.store(sid)

    def store(self, store_id: int) -> Optional[dict]:
        return self.one("SELECT * FROM stores WHERE id=?", store_id)

    def stores(self) -> list[dict]:
        return self.q("SELECT * FROM stores ORDER BY id")

    @staticmethod
    def is_active(store: dict, now: float | None = None) -> bool:
        return store["status"] == "active" and store["paid_until"] > (now or time.time())

    def active_stores(self) -> list[dict]:
        return [s for s in self.stores() if self.is_active(s)]

    def extend(self, store_id: int, months: float, amount: float | None = None, by_chat: int | None = None,
               note: str | None = None) -> dict:
        s = self.store(store_id)
        if not s:
            raise KeyError(store_id)
        base = max(s["paid_until"], time.time())
        with self._tx() as c:
            c.execute("UPDATE stores SET paid_until=? WHERE id=?", (base + months * MONTH, store_id))
            c.execute("INSERT INTO payments (store_id, months, amount, note, by_chat, created_at) VALUES (?,?,?,?,?,?)",
                      (store_id, months, amount, note, by_chat, time.time()))
        return self.store(store_id)

    def set_status(self, store_id: int, status: str) -> None:
        assert status in ("active", "paused")
        self.ex("UPDATE stores SET status=? WHERE id=?", status, store_id)

    def store_by_code(self, code: str) -> Optional[dict]:
        return self.one("SELECT * FROM stores WHERE code=?", code.strip().upper())

    def rules(self, store_id: int) -> dict:
        s = self.store(store_id)
        return json.loads(s["rules_json"]) if s and s["rules_json"] else {}

    # ---------------- owners ----------------
    def add_owner(self, store_id: int, chat_id: int, name: str | None = None) -> None:
        self.ex("INSERT OR IGNORE INTO owners (chat_id, store_id, name, added_at) VALUES (?,?,?,?)",
                chat_id, store_id, name, time.time())

    def owner_chats(self, store_id: int) -> list[int]:
        return [r["chat_id"] for r in self.q("SELECT chat_id FROM owners WHERE store_id=?", store_id)]

    def stores_of(self, chat_id: int) -> list[dict]:
        return self.q("SELECT s.* FROM stores s JOIN owners o ON o.store_id=s.id WHERE o.chat_id=? ORDER BY s.id",
                      chat_id)

    def is_owner(self, chat_id: int, store_id: int) -> bool:
        return bool(self.one("SELECT 1 FROM owners WHERE chat_id=? AND store_id=?", chat_id, store_id))

    # ---------------- cameras ----------------
    def add_camera(self, store_id: int, name: str, kind: str, url_enc: str | None = None, serial: str | None = None,
                   code_enc: str | None = None, channel: int = 1) -> int:
        now = time.time()
        return self.ex("INSERT INTO cameras (store_id, name, kind, url_enc, serial, code_enc, channel, created_at, "
                       "updated_at) VALUES (?,?,?,?,?,?,?,?,?)",
                       store_id, name, kind, url_enc, serial, code_enc, channel, now, now)

    def camera(self, camera_id: int) -> Optional[dict]:
        return self.one("SELECT * FROM cameras WHERE id=?", camera_id)

    def cameras(self, store_id: int, enabled_only: bool = False) -> list[dict]:
        sql = "SELECT * FROM cameras WHERE store_id=?" + (" AND enabled=1" if enabled_only else "") + " ORDER BY id"
        return self.q(sql, store_id)

    def set_zones(self, camera_id: int, zones: dict) -> None:
        self.ex("UPDATE cameras SET zones_json=?, updated_at=? WHERE id=?", json.dumps(zones), time.time(), camera_id)

    def delete_camera(self, camera_id: int) -> None:
        self.ex("DELETE FROM cameras WHERE id=?", camera_id)

    def heartbeat(self, camera_id: int, fps: float | None, error: str | None = None) -> None:
        if error:
            self.ex("UPDATE cameras SET last_error=? WHERE id=?", error[:300], camera_id)
        else:
            self.ex("UPDATE cameras SET last_frame_at=?, fps=?, last_error=NULL WHERE id=?", time.time(), fps, camera_id)

    # ---------------- events ----------------
    def event(self, event_id: int) -> Optional[dict]:
        return self.one("SELECT * FROM events WHERE id=?", event_id)

    def review(self, event_id: int, status: str, reviewer: str) -> bool:
        assert status in ("confirmed", "false_alarm")
        return self.ex("UPDATE events SET status=?, reviewed_by=?, reviewed_at=? WHERE id=?",
                       status, reviewer, time.time(), event_id) > 0

    def stats(self, store_id: int | None = None, since: float = 0) -> dict[str, Any]:
        where, args = "WHERE created_at>=? AND test_id IS NULL", [since]
        if store_id is not None:
            where += " AND store_id=?"
            args.append(store_id)
        rows = self.q(f"SELECT status, COUNT(*) n FROM events {where} GROUP BY status", *args)
        d = {r["status"]: r["n"] for r in rows}
        d["total"] = sum(d.values())
        return d

    # ---------------- tests (video uploaded to the bot) ----------------
    def add_test(self, chat_id: int, video_path: str) -> int:
        return self.ex("INSERT INTO tests (chat_id, video_path, created_at) VALUES (?,?,?)", chat_id, video_path,
                       time.time())

    def test(self, test_id: int) -> Optional[dict]:
        return self.one("SELECT * FROM tests WHERE id=?", test_id)

    def next_queued_test(self) -> Optional[dict]:
        with self._tx() as c:
            r = c.execute("SELECT * FROM tests WHERE status='queued' ORDER BY id LIMIT 1").fetchone()
            if not r:
                return None
            c.execute("UPDATE tests SET status='running' WHERE id=?", (r["id"],))
            return dict(r)


REQUIRED_ZONES = {"shelf": "Javon", "checkout": "Kassa", "staff": "Xodim", "exit": "Chiqish"}


def store_zone_summary(cameras: list[dict]) -> dict[str, list[str]]:
    """Which zone kinds exist in the store, and on which cameras: {"shelf": ["Kamera 1", ...], ...}.
    A store with several cameras only needs each zone kind on *some* camera, not on every one."""
    out: dict[str, list[str]] = {k: [] for k in REQUIRED_ZONES}
    for c in cameras:
        try:
            zones = json.loads(c.get("zones_json") or "{}").get("zones", [])
        except ValueError:
            zones = []
        for k in {z.get("kind") for z in zones}:
            if k in out and c["name"] not in out[k]:
                out[k].append(c["name"])
    return out


def missing_zone_hint(summary: dict[str, list[str]]) -> str | None:
    missing = [REQUIRED_ZONES[k] for k, cams in summary.items() if not cams]
    if not missing:
        return None
    tips = {"Javon": "javon oldidagi polga", "Kassa": "kassa oldida xaridor turadigan joyga",
            "Xodim": "kassir o'tiradigan joyga (navbat qoidasi uchun)", "Chiqish": "eshik oldidagi polga"}
    return "Do'konda hali yo'q: " + ", ".join(f"{m} ({tips[m]})" for m in missing) + \
           ". Bu zonani uni ko'radigan kamerada chizing."


class _Tx:
    def __init__(self, conn: sqlite3.Connection):
        self.c = conn

    def __enter__(self):
        self.c.execute("BEGIN IMMEDIATE")
        return self.c

    def __exit__(self, et, ev, tb):
        self.c.execute("COMMIT" if et is None else "ROLLBACK")


class StoreEvents:
    """Adapter with the interface CameraPipeline expects from app.storage.EventStore."""

    def __init__(self, db: Database, store_id: int, test_id: int | None = None):
        self.db, self.store_id, self.test_id = db, store_id, test_id

    def add(self, camera_id: str, alert, snapshot_path: str | None = None) -> int:
        return self.db.ex(
            "INSERT INTO events (store_id, camera_id, track_id, created_at, video_ts, severity, reason, shelf_seconds,"
            " checkout_seconds, concealed, snapshot_path, cameras, test_id) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            self.store_id, camera_id, alert.track_id, time.time(), alert.timestamp, alert.severity, alert.reason,
            alert.shelf_seconds, alert.checkout_seconds, int(alert.concealed), snapshot_path,
            ",".join(getattr(alert, "cameras", None) or [camera_id]), self.test_id)

    def set_snapshot(self, event_id: int, path: str) -> None:
        self.db.ex("UPDATE events SET snapshot_path=? WHERE id=?", path, event_id)

    def set_shelf_snapshot(self, event_id: int, path: str, camera_name: str) -> None:
        self.db.ex("UPDATE events SET shelf_snapshot_path=?, shelf_camera=? WHERE id=?", path, camera_name, event_id)

    def set_clip(self, event_id: int, clip_path: str) -> None:
        self.db.ex("UPDATE events SET clip_path=? WHERE id=?", clip_path, event_id)

    def get(self, event_id: int) -> Optional[dict]:
        return self.db.event(event_id)
