"""Analysis worker.

A supervisor keeps one process per *active* store (paid, not paused, with at least one
camera that has zones). Inside a store process every camera runs on its own thread, all
sharing one BehaviorAnalyzer so a person can be followed from the shelf camera to the door
camera. Videos uploaded to the bot ("test mode") are processed one at a time.

    python -m server.worker
"""
from __future__ import annotations

import json
import logging
import multiprocessing as mp
import os
import signal
import threading
import time
from pathlib import Path

import cv2

from app.behavior import BehaviorAnalyzer, Rules
from app.pipeline import CameraPipeline
from app.reid import GlobalRegistry
from app.stream import FileSource
from app.zones import ZoneMap

from .alerts import AlertSender, _remove
from .crypto import Vault
from .db import Database, StoreEvents
from .settings import Settings, load_settings
from .sources import open_camera
from .telegram import Telegram

log = logging.getLogger("worker")


def media_dir(settings: Settings) -> Path:
    return settings.data_dir / "media"


def has_zones(cam: dict) -> bool:
    try:
        return bool(json.loads(cam["zones_json"] or "{}").get("zones"))
    except ValueError:
        return False


def store_signature(db: Database, store: dict) -> tuple:
    cams = [c for c in db.cameras(store["id"], enabled_only=True) if has_zones(c)]
    return tuple((c["id"], c["updated_at"]) for c in cams) + (store["rules_json"],)


# ---------------------------------------------------------------- store process
def _camera_loop(cam: dict, store_id: int, analyzer: BehaviorAnalyzer, sender: AlertSender, db: Database,
                 settings: Settings, vault: Vault, stop: threading.Event) -> None:
    from app.onnx_detector import OnnxPoseTracker

    name = cam["name"]
    zones = ZoneMap.from_dict(json.loads(cam["zones_json"]))
    while not stop.is_set():
        src = None
        try:
            src = open_camera(cam, vault, settings)
            tracker = OnnxPoseTracker(str(settings.model_path), conf=0.35, imgsz=settings.camera_imgsz, threads=1,
                                      fps=settings.analysis_fps)
            pipe = CameraPipeline(str(cam["id"]), name, tracker, zones, analyzer.rules, StoreEvents(db, store_id),
                                  sender, media_dir(settings), settings.analysis_fps, 6, 6, analyzer=analyzer)
            n, t_beat = 0, time.time()
            for i, ts, frame in src.frames():
                if stop.is_set():
                    break
                pipe.process(i, ts, frame)
                n += 1
                if time.time() - t_beat >= 10:
                    db.heartbeat(cam["id"], round(n / (time.time() - t_beat), 1))
                    n, t_beat = 0, time.time()
            pipe.recorder.flush()
        except Exception as e:  # noqa: BLE001 — keep the camera thread alive no matter what
            log.warning("Kamera %s (%s) xatosi: %s", cam["id"], name, e)
            db.heartbeat(cam["id"], None, error=str(e))
        finally:
            if src is not None and hasattr(src, "stop"):
                src.stop()
        stop.wait(10)  # reconnect delay


def run_store(store_id: int) -> None:
    logging.basicConfig(level=logging.INFO, format=f"%(asctime)s store{store_id} %(levelname)s %(message)s")
    settings = load_settings()
    db, vault = Database(settings.db_path), Vault(settings.secret_key)
    tg = Telegram(settings.bot_token, settings.telegram_api)
    store = db.store(store_id)
    analyzer = BehaviorAnalyzer(rules=Rules.from_dict(db.rules(store_id)), registry=GlobalRegistry())
    sender = AlertSender(tg, lambda: db.owner_chats(store_id), store["name"], settings.keep_media)
    stop = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    cams = [c for c in db.cameras(store_id, enabled_only=True) if has_zones(c)]
    for cam in cams:
        threading.Thread(target=_camera_loop, args=(cam, store_id, analyzer, sender, db, settings, vault, stop),
                         daemon=True, name=f"cam{cam['id']}").start()
    log.info("Do'kon %s (%s): %d kamera ishga tushdi", store_id, store["name"], len(cams))
    while not stop.wait(30):
        s = db.store(store_id)
        if not s or not db.is_active(s):
            log.info("Do'kon %s faol emas, to'xtatilmoqda", store_id)
            stop.set()
    sender.wait(60)


# ---------------------------------------------------------------- test videos
def run_test(test_id: int) -> None:
    logging.basicConfig(level=logging.INFO, format=f"%(asctime)s test{test_id} %(levelname)s %(message)s")
    from app.onnx_detector import OnnxPoseTracker

    settings = load_settings()
    db = Database(settings.db_path)
    tg = Telegram(settings.bot_token, settings.telegram_api)
    t = db.test(test_id)
    chat = t["chat_id"]
    try:
        src = FileSource(t["video_path"], 10)
        cap = cv2.VideoCapture(t["video_path"])
        w, h = cap.get(cv2.CAP_PROP_FRAME_WIDTH), cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
        cap.release()
        imgsz = 1280 if max(w, h) >= 1000 else 640
        tracker = OnnxPoseTracker(str(settings.model_path), conf=0.3, imgsz=imgsz, threads=os.cpu_count() or 2,
                                  fps=src.fps)
        sender = AlertSender(tg, lambda: [chat], "Sinov videosi", settings.keep_media)
        pipe = CameraPipeline(f"test{test_id}", "Sinov videosi", tracker,
                              ZoneMap.from_dict(json.loads(t["zones_json"])), Rules(), StoreEvents(db, 0, test_id),
                              sender, media_dir(settings), src.fps, 6, 4,
                              analyzer=BehaviorAnalyzer(rules=Rules(), registry=GlobalRegistry()))
        for i, ts, frame in src.frames():
            pipe.process(i, ts, frame)
        pipe.finish()
        sender.wait(300)
        events = db.q("SELECT * FROM events WHERE test_id=? ORDER BY id", test_id)
        lines = [f"✅ Tahlil tugadi. Shubhali holatlar: {len(events)}"]
        for e in events:
            lines.append(f"• #{e['id']} — {e['video_ts']:.0f}-soniya: javonda {e['shelf_seconds']} s, "
                         f"kassada {e['checkout_seconds']} s")
        if not events:
            lines.append("Kassadan o'tmay chiqqan odam topilmadi.")
        tg.send_message(chat, "\n".join(lines))
        db.ex("UPDATE tests SET status='done', result_json=? WHERE id=?", json.dumps({"events": len(events)}), test_id)
    except Exception as e:  # noqa: BLE001
        log.exception("Sinov xatosi")
        db.ex("UPDATE tests SET status='failed', result_json=? WHERE id=?", json.dumps({"error": str(e)}), test_id)
        try:
            tg.send_message(chat, f"❌ Videoni tahlil qilib bo'lmadi: {e}")
        except Exception:  # noqa: BLE001
            pass
    finally:
        if not settings.keep_media:
            _remove(t["video_path"])


# ---------------------------------------------------------------- supervisor
class Supervisor:
    def __init__(self, settings: Settings | None = None, ctx=None):
        self.settings = settings or load_settings()
        self.db = Database(self.settings.db_path)
        self.ctx = ctx or mp.get_context("spawn")
        self.procs: dict[int, tuple] = {}     # store_id -> (process, signature)
        self.test_proc = None
        self.failures: dict[int, tuple[int, float]] = {}

    def tick(self) -> None:
        desired = {}
        for s in self.db.active_stores():
            sig = store_signature(self.db, s)
            if len(sig) > 1:  # at least one camera with zones
                desired[s["id"]] = sig
        for sid, (p, sig) in list(self.procs.items()):
            if sid not in desired or desired[sid] != sig or not p.is_alive():
                if p.is_alive():
                    p.terminate()
                    p.join(15)
                    if p.is_alive():
                        p.kill()
                elif sid in desired and desired[sid] == sig:
                    n, _ = self.failures.get(sid, (0, 0))
                    self.failures[sid] = (n + 1, time.time())
                    log.warning("Do'kon %s jarayoni to'xtab qoldi (%d-marta)", sid, n + 1)
                del self.procs[sid]
        for sid, sig in desired.items():
            if sid not in self.procs:
                n, last = self.failures.get(sid, (0, 0))
                if n and time.time() - last < min(300, 10 * 2 ** n):  # backoff after crashes
                    continue
                p = self.ctx.Process(target=run_store, args=(sid,), name=f"store{sid}", daemon=True)
                p.start()
                self.procs[sid] = (p, sig)
                log.info("Do'kon %s jarayoni ishga tushdi", sid)
        if self.test_proc is None or not self.test_proc.is_alive():
            t = self.db.next_queued_test()
            if t:
                self.test_proc = self.ctx.Process(target=run_test, args=(t["id"],), daemon=True)
                self.test_proc.start()

    def stop(self) -> None:
        for p, _ in self.procs.values():
            p.terminate()
        for p, _ in self.procs.values():
            p.join(10)
        if self.test_proc is not None and self.test_proc.is_alive():
            self.test_proc.terminate()

    def run_forever(self, interval: float = 10) -> None:
        stop = threading.Event()
        signal.signal(signal.SIGTERM, lambda *_: stop.set())
        signal.signal(signal.SIGINT, lambda *_: stop.set())
        log.info("Worker ishga tushdi")
        while not stop.is_set():
            try:
                self.tick()
            except Exception:  # noqa: BLE001
                log.exception("Supervisor xatosi")
            stop.wait(interval)
        self.stop()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s worker %(levelname)s %(message)s")
    Supervisor().run_forever()


if __name__ == "__main__":
    main()
