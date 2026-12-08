import numpy as np

from app.motion import MotionGate
from app.pipeline import CameraPipeline
from app.behavior import Rules
from app.detector import Person
from app.zones import ZoneMap


def frame(shift=0):
    img = np.full((360, 640, 3), 120, np.uint8)
    img[100:260, 200 + shift:260 + shift] = 30          # a dark "person"
    return img


def test_gate_skips_still_scene_but_keeps_alive():
    g = MotionGate(idle_interval=2.0)
    runs = [g.should_run(frame(), t / 5) for t in range(50)]   # 10 s still at 5 fps
    assert runs[0] and sum(runs) <= 7                            # first + one keep-alive every 2 s
    assert g.should_run(frame(40), 10.0)                         # movement -> runs at once


class CountingTracker:
    def __init__(self):
        self.calls = 0

    def update(self, frame, i):
        self.calls += 1
        return [Person(1, (200, 100, 260, 260))]


def test_pipeline_reuses_people_when_skipping(tmp_path):
    from app.storage import EventStore
    from app.notifier import NullNotifier
    tr = CountingTracker()
    pipe = CameraPipeline("c", "c", tr, ZoneMap([]), Rules(), EventStore(tmp_path / "e.db"), NullNotifier(),
                          tmp_path, 5, gate=MotionGate())
    for i in range(25):
        pipe.process(i, i / 5, frame())
    assert tr.calls <= 4                                         # detector ran rarely
    st = next(iter(pipe.analyzer.tracks.values()))
    assert st.last_seen >= 4.6                                   # but the person stayed tracked every frame
