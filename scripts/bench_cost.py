"""How much CPU (and money) does ONE camera cost? Runs the real pipeline on a video, single-threaded,
and reports CPU-seconds per second of video, cameras per core and $ per camera per month.
It also prints the alerts, so a cheaper setting that loses accuracy is visible at once.

    python scripts/bench_cost.py --video cam.mp4 --zones zones.json --imgsz 480 --fps 4 --gate --model models/pose_int8.onnx

On the server (uses the last test video sent to the bot, with the zones drawn for it):
    docker compose exec worker python scripts/bench_cost.py --latest-test
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.behavior import Rules  # noqa: E402
from app.motion import MotionGate  # noqa: E402
from app.notifier import NullNotifier  # noqa: E402
from app.onnx_detector import OnnxPoseTracker  # noqa: E402
from app.pipeline import CameraPipeline  # noqa: E402
from app.storage import EventStore  # noqa: E402
from app.stream import FileSource  # noqa: E402
from app.zones import ZoneMap  # noqa: E402


def run(video: str, zones: str, model: str, imgsz: int, fps: float, gate: bool) -> dict:
    src = FileSource(video, fps)
    duration = None
    tmp = Path(tempfile.mkdtemp())
    tracker = OnnxPoseTracker(model, conf=0.3, imgsz=imgsz, threads=1, fps=src.fps)
    g = MotionGate() if gate else None
    pipe = CameraPipeline("bench", "bench", tracker, ZoneMap.from_dict(json.loads(Path(zones).read_text())), Rules(),
                          EventStore(tmp / "e.db"), NullNotifier(), tmp, src.fps, 4, 2, gate=g)
    import logging
    logging.disable(logging.WARNING)
    c0, w0 = time.process_time(), time.time()
    last_ts = 0.0
    for i, ts, frame in src.frames():
        pipe.process(i, ts, frame)
        last_ts = ts
    pipe.recorder.flush()
    cpu, wall = time.process_time() - c0, time.time() - w0
    duration = last_ts + 1.0 / src.native_fps
    events = pipe.store.list()
    return {"cpu_per_s": cpu / duration, "wall": wall, "duration": duration,
            "detector_share": (g.runs / max(1, g.runs + g.skips)) if g else 1.0,
            "alerts": sorted(round(e["video_ts"], 1) for e in events)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video")
    ap.add_argument("--zones")
    ap.add_argument("--latest-test", action="store_true",
                    help="use the newest test video sent to the bot (server); implies --gate and the INT8 model")
    ap.add_argument("--model", default="models/pose.onnx")
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--fps", type=float, default=5)
    ap.add_argument("--gate", action="store_true")
    ap.add_argument("--core-usd", type=float, default=3.3, help="price of one vCPU per month, $")
    a = ap.parse_args()
    if a.latest_test:
        from server.db import Database
        from server.settings import load_settings
        s = load_settings()
        t = next((t for t in Database(s.db_path).q("SELECT * FROM tests WHERE zones_json IS NOT NULL ORDER BY id DESC")
                  if t["video_path"] and Path(t["video_path"]).exists()), None)
        if not t:
            raise SystemExit("Sinov videosi topilmadi. Botga video yuboring, zonalarni chizing va 24 soat ichida qayta urining.")
        zf = Path(tempfile.mkdtemp()) / "zones.json"
        zf.write_text(t["zones_json"])
        a.video, a.zones, a.gate = t["video_path"], str(zf), True
        if a.model == "models/pose.onnx":
            a.model = str(s.model_path)
        print(f"Sinov #{t['id']} videosi o'lchanmoqda (1–3 daqiqa)...", flush=True)
    if not (a.video and a.zones):
        raise SystemExit("--video va --zones yoki --latest-test kerak")
    r = run(a.video, a.zones, a.model, a.imgsz, a.fps, a.gate)
    per_core = 1 / r["cpu_per_s"]
    if a.latest_test:
        print(f"\nNATIJA: bitta kamera {r['cpu_per_s']:.2f} yadro yeydi (shu videoda), 1 yadroga ~{per_core:.1f} kamera sig'adi."
              f"\nShu natijani rasmga olib yuboring.\n")
    print(json.dumps({"model": Path(a.model).name, "imgsz": a.imgsz, "fps": a.fps, "gate": a.gate,
                      "cpu_cores_per_camera": round(r["cpu_per_s"], 3), "cameras_per_core": round(per_core, 1),
                      "usd_per_camera_month": round(a.core_usd * r["cpu_per_s"], 2),
                      "detector_ran_share": round(r["detector_share"], 2), "alerts_at_s": r["alerts"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
