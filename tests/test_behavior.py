import numpy as np

from app.behavior import BehaviorAnalyzer, Rules, hand_at_hip
from app.detector import Person
from app.zones import Zone, ZoneMap

ZONES = ZoneMap([
    Zone("shelf", "shelf", [(0, 0), (100, 0), (100, 100), (0, 100)]),
    Zone("kassa", "checkout", [(200, 0), (300, 0), (300, 100), (200, 100)]),
    Zone("exit", "exit", [(400, 0), (500, 0), (500, 100), (400, 100)]),
])


def at(x, tid=1, kp=None):
    # foot point = bottom-centre -> (x, 50)
    return Person(tid, (x - 10, 0, x + 10, 50), keypoints=kp)


def walk(analyzer, plan, t0=0.0, dt=0.1, tid=1, kp=None):
    """plan: list of (x, seconds). Returns all alerts and the end time."""
    alerts, t = [], t0
    for x, secs in plan:
        for _ in range(int(round(secs / dt))):
            alerts += analyzer.update([at(x, tid, kp)], t)
            t += dt
    return alerts, t


def test_zone_contains():
    z = ZONES.zones[0]
    assert z.contains(50, 50) and not z.contains(150, 50)
    assert ZONES.kinds_at(250, 50) == {"checkout"}


def test_paid_customer_no_alert():
    a = BehaviorAnalyzer(ZONES)
    alerts, _ = walk(a, [(150, 1), (50, 5), (150, 1), (250, 6), (350, 1), (450, 2)])
    assert alerts == []


def test_skipped_checkout_alerts_once():
    a = BehaviorAnalyzer(ZONES)
    alerts, _ = walk(a, [(50, 5), (350, 1), (450, 3)])
    assert len(alerts) == 1
    assert alerts[0].severity == "medium" and alerts[0].track_id == 1


def test_walking_through_checkout_quickly_still_alerts():
    a = BehaviorAnalyzer(ZONES)
    alerts, _ = walk(a, [(50, 5), (250, 1), (450, 2)])
    assert len(alerts) == 1


def test_entering_through_exit_no_alert():
    a = BehaviorAnalyzer(ZONES)
    alerts, _ = walk(a, [(450, 3), (350, 2), (450, 3)])
    assert alerts == []


def test_brief_shelf_glance_no_alert():
    a = BehaviorAnalyzer(ZONES)
    alerts, _ = walk(a, [(50, 1), (450, 3)])
    assert alerts == []


def _kp(conceal: bool):
    kp = np.zeros((17, 3))
    kp[:, 2] = 0.9
    kp[11] = (0, 30, 0.9)
    kp[12] = (10, 30, 0.9)
    kp[9] = (1, 31, 0.9) if conceal else (0, 5, 0.9)
    kp[10] = (40, 5, 0.9)
    return kp


def test_hand_at_hip():
    assert hand_at_hip(_kp(True), (0, 0, 20, 50))
    assert not hand_at_hip(_kp(False), (0, 0, 20, 50))
    assert not hand_at_hip(None, (0, 0, 20, 50))


def test_concealment_gives_high_severity():
    a = BehaviorAnalyzer(ZONES)
    alerts, _ = walk(a, [(50, 5), (350, 2), (450, 2)], kp=_kp(True))
    assert len(alerts) == 1 and alerts[0].severity == "high" and alerts[0].concealed


def test_require_concealment():
    a = BehaviorAnalyzer(ZONES, Rules(require_concealment=True))
    alerts, _ = walk(a, [(50, 5), (450, 3)], kp=_kp(False))
    assert alerts == []


def test_tracks_expire_and_gaps_ignored():
    a = BehaviorAnalyzer(ZONES, Rules(track_ttl_seconds=2))
    a.update([at(50)], 0.0)
    a.update([at(50)], 100.0)  # huge gap -> not counted as 100s at shelf
    assert a.tracks[1].shelf_seconds == 0.0
    a.update([], 200.0)
    assert 1 not in a.tracks


def test_staff_never_alerted():
    zm = ZoneMap(ZONES.zones + [Zone("kassir", "staff", [(600, 0), (700, 0), (700, 100), (600, 100)])])
    a = BehaviorAnalyzer(zm, Rules(staff_seconds=5))
    alerts, t = walk(a, [(650, 6), (50, 5), (450, 3)])
    assert alerts == [] and a.tracks[1].is_staff


def test_return_visit_starts_fresh():
    a = BehaviorAnalyzer(ZONES)
    alerts, t = walk(a, [(50, 5), (250, 6), (450, 2)])   # 1st visit: paid
    assert alerts == []
    alerts, _ = walk(a, [(450, 1), (50, 5), (450, 2)], t0=t + 30)  # comes back, steals
    assert len(alerts) == 1


def test_short_disappearance_is_same_visit():
    a = BehaviorAnalyzer(ZONES)
    alerts, t = walk(a, [(50, 5), (250, 6), (450, 1)])
    alerts, _ = walk(a, [(450, 2)], t0=t + 3)   # occlusion near the door, not a new visit
    assert alerts == []


def test_vanish_at_exit_alerts():
    a = BehaviorAnalyzer(ZONES)
    alerts, t = walk(a, [(50, 5), (390, 0.5)])       # last seen just before the door
    assert alerts == []
    alerts = a.update([], t + 1.0)
    assert alerts == []                               # too early
    alerts = a.update([], t + 3.5)
    assert len(alerts) == 1 and "g'oyib" in alerts[0].reason


def test_vanish_mid_store_no_alert():
    a = BehaviorAnalyzer(ZONES)
    alerts, t = walk(a, [(50, 5), (150, 0.5)])        # occluded in the middle of the shop
    assert a.update([], t + 10) == []


def test_vanish_after_paying_no_alert():
    a = BehaviorAnalyzer(ZONES)
    alerts, t = walk(a, [(50, 5), (250, 6), (390, 0.5)])
    assert a.update([], t + 10) == []


# ---- queue at the till and partial payment ----------------------------------------------------
QZONES = ZoneMap(ZONES.zones + [Zone("kassir", "staff", [(310, 0), (340, 0), (340, 100), (310, 100)])])


def test_queue_back_person_leaves_without_paying():
    a = BehaviorAnalyzer(QZONES)
    t = 0.0
    for _ in range(50):                                   # both pick items at the shelf
        a.update([at(40, 1), at(60, 2)], t)
        t += 0.1
    for _ in range(60):                                   # 6 s in the till zone: #1 at the counter, #2 queuing behind
        a.update([at(290, 1), at(210, 2)], t)
        t += 0.1
    assert a.tracks[1].checkout_seconds > 5 and a.tracks[2].checkout_seconds == 0
    alerts = []
    for _ in range(20):                                   # #2 gives up and walks out; #1 has paid and leaves too
        alerts += a.update([at(450, 1), at(460, 2)], t)
        t += 0.1
    assert [x.track_id for x in alerts] == [2]
    assert "kassaga keldi" in alerts[0].reason


def test_queue_rule_off_without_staff_zone():
    a = BehaviorAnalyzer(ZONES)                           # no staff zone -> everyone in the till zone counts
    t = 0.0
    for _ in range(60):
        a.update([at(290, 1), at(210, 2)], t)
        t += 0.1
    assert a.tracks[1].checkout_seconds > 5 and a.tracks[2].checkout_seconds > 5


def test_partial_payment_alert_only_when_enabled():
    for enabled, expected in ((False, 0), (True, 1)):
        a = BehaviorAnalyzer(QZONES, Rules(alert_concealed_even_if_paid=enabled))
        alerts, t = walk(a, [(50, 5)], kp=_kp(True))      # hides something at the shelf
        more, _ = walk(a, [(290, 6), (450, 2)], t0=t)     # then pays and leaves
        alerts += more
        assert len(alerts) == expected
        if expected:
            assert alerts[0].severity == "low" and "To'lagan" in alerts[0].reason


def test_pocket_far_from_shelf_is_not_concealment():
    a = BehaviorAnalyzer(QZONES)
    _, t = walk(a, [(50, 5), (150, 4)], kp=_kp(False))
    walk(a, [(370, 2)], t0=t, kp=_kp(True))               # reaches for a wallet long after leaving the shelf
    assert not a.tracks[1].concealed
