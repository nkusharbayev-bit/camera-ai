"""Store-wide behaviour state machine.

Rule: a person who spent time at a shelf, did NOT spend time at the checkout,
and then reached the exit is flagged as *suspicious*. If the pose model also
saw a hand held at the hip/pocket after the shelf visit, severity is high.

Works with one camera or many: with a `GlobalRegistry`, the same person seen
on the shelf camera, the checkout camera and the door camera shares one state.

The system never decides that someone is a thief -- it only raises an alert
for a human to review.
"""
from __future__ import annotations

import threading
from dataclasses import dataclass, field
from typing import Optional

from .reid import GlobalRegistry, appearance_signature

# COCO keypoint indices used by YOLO pose models
L_WRIST, R_WRIST, L_HIP, R_HIP = 9, 10, 11, 12


@dataclass
class Rules:
    min_shelf_seconds: float = 3.0       # time at shelf before we assume an item may have been taken
    min_checkout_seconds: float = 4.0    # time at checkout that counts as "paid"
    min_exit_seconds: float = 0.3        # debounce: must stay in exit zone this long
    conceal_seconds: float = 1.0         # wrist-at-hip duration that counts as possible concealment
    require_concealment: bool = False    # if True, only alert when concealment was also seen
    track_ttl_seconds: float = 900.0     # forget a person after not being seen on any camera this long
    max_gap_seconds: float = 1.0         # ignore time gaps larger than this when accumulating dwell
    alert_on_vanish: bool = True         # unpaid shopper lost from view right at the exit => treat as left
    vanish_seconds: float = 3.0          # ...if not seen again on any camera for this long
    near_exit_ratio: float = 0.3         # "at the exit" = within this fraction of body height from the exit zone
    new_visit_seconds: float = 15.0      # left via the exit and gone this long => next sighting is a new visit
    staff_seconds: float = 10.0          # this long in a "staff" zone (behind the till) => employee, never alerted
    queue_aware: bool = True             # in the checkout zone only the person closest to the cashier is "paying"
    conceal_window_seconds: float = 3.0  # concealment counts only at the shelf or this long after leaving it
    alert_concealed_even_if_paid: bool = False  # paid, but hid something at the shelf -> low-severity alert

    @classmethod
    def from_dict(cls, d: dict | None) -> "Rules":
        d = d or {}
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})


@dataclass
class TrackState:
    track_id: int                 # global person id (or local track id in single-camera mode)
    first_seen: float
    last_seen: float
    shelf_seconds: float = 0.0
    checkout_seconds: float = 0.0
    exit_seconds: float = 0.0
    staff_zone_seconds: float = 0.0
    last_shelf_ts: float = -1e9
    is_staff: bool = False
    conceal_seconds: float = 0.0
    concealed: bool = False
    alerted: bool = False
    path: list[str] = field(default_factory=list)  # ordered list of zone kinds visited
    cameras: list[str] = field(default_factory=list)
    shelf_evidence: Optional[tuple[str, bytes]] = None  # (camera name, jpeg) from the shelf moment
    shelf_evidence_ts: float = -1e9
    last_camera: Optional[str] = None
    last_bbox: Optional[tuple] = None
    last_near_exit: bool = False

    @property
    def visited_shelf(self) -> bool:
        return "shelf" in self.path

    def note_zone(self, kind: str) -> None:
        if not self.path or self.path[-1] != kind:
            self.path.append(kind)

    def start_new_visit(self, ts: float) -> None:
        """Person left the shop and came back: dwell times of the previous visit no longer count."""
        self.first_seen = ts
        self.shelf_seconds = self.checkout_seconds = self.exit_seconds = self.conceal_seconds = 0.0
        self.concealed = self.alerted = False
        self.last_shelf_ts = -1e9
        self.path = []
        self.shelf_evidence = None
        self.shelf_evidence_ts = -1e9

    def merge(self, other: "TrackState") -> None:
        self.first_seen = min(self.first_seen, other.first_seen)
        self.last_seen = max(self.last_seen, other.last_seen)
        self.shelf_seconds += other.shelf_seconds
        self.checkout_seconds += other.checkout_seconds
        self.conceal_seconds += other.conceal_seconds
        self.concealed |= other.concealed
        self.alerted |= other.alerted
        self.staff_zone_seconds += other.staff_zone_seconds
        self.is_staff |= other.is_staff
        for k in other.path:
            self.note_zone(k)
        for c in other.cameras:
            if c not in self.cameras:
                self.cameras.append(c)
        if self.shelf_evidence is None:
            self.shelf_evidence = other.shelf_evidence


@dataclass
class Alert:
    track_id: int
    timestamp: float
    severity: str  # "high" | "medium"
    reason: str
    shelf_seconds: float
    checkout_seconds: float
    concealed: bool
    bbox: Optional[tuple[float, float, float, float]] = None
    camera_id: Optional[str] = None
    cameras: list[str] = field(default_factory=list)
    shelf_evidence: Optional[tuple[str, bytes]] = None


@dataclass
class Observation:
    """What the analyzer saw for one person on one camera in the last update (for drawing)."""
    person: object
    key: Optional[int]
    kinds: set


def hand_at_hip(keypoints, bbox, conf_thr: float = 0.4) -> bool:
    """Heuristic: a wrist is close to a hip (hand in pocket / under clothes / into bag)."""
    if keypoints is None:
        return False
    try:
        kp = [tuple(map(float, k)) for k in keypoints]
    except (TypeError, ValueError):
        return False
    if len(kp) <= R_HIP:
        return False
    x1, y1, x2, y2 = bbox
    h = max(y2 - y1, 1.0)
    thr = 0.12 * h

    def ok(i):
        return len(kp[i]) < 3 or kp[i][2] >= conf_thr

    for w in (L_WRIST, R_WRIST):
        if not ok(w):
            continue
        for hp in (L_HIP, R_HIP):
            if not ok(hp):
                continue
            dx, dy = kp[w][0] - kp[hp][0], kp[w][1] - kp[hp][1]
            if (dx * dx + dy * dy) ** 0.5 < thr:
                return True
    return False


class BehaviorAnalyzer:
    """One instance per store. Thread-safe: camera threads call update() concurrently."""

    def __init__(self, zone_map=None, rules: Rules | None = None, registry: GlobalRegistry | None = None):
        self.zone_map = zone_map          # default zones (single-camera use)
        self.rules = rules or Rules()
        self.registry = registry
        self.tracks: dict[int, TrackState] = {}
        self.last_observations: dict[str, list[Observation]] = {}
        # camera -> {local track id: (global key, bbox, last ts, observations)}: re-attach re-numbered tracks
        self._local_seen: dict[str, dict[int, tuple[int, tuple, float, int]]] = {}
        self._lock = threading.Lock()

    def key_for(self, camera_id: str, track_id: int, frame=None, bbox=None, ts: float = 0.0,
                active: frozenset = frozenset(), busy_keys: set | None = None) -> int:
        if self.registry is None:
            return track_id
        seen = self._local_seen.setdefault(camera_id, {})
        if track_id not in seen and bbox is not None:
            prev = self._continuation(seen, bbox, ts, active, busy_keys or set())
            if prev is not None:
                self.registry.bind(camera_id, track_id, prev, ts)
        sig = appearance_signature(frame, bbox) if frame is not None and bbox is not None else None
        key = self.registry.resolve(camera_id, track_id, sig, ts)
        if bbox is not None:
            n = seen[track_id][3] + 1 if track_id in seen else 1
            seen[track_id] = (key, tuple(map(float, bbox)), ts, n)
        if busy_keys is not None:
            busy_keys.add(key)
        return key

    @staticmethod
    def _continuation(seen: dict, bbox, ts: float, active, busy_keys: set, max_gap: float = 1.5,
                      min_obs: int = 3) -> Optional[int]:
        """A brand-new local track that starts right where another track on this camera was just lost
        is the same person (the tracker re-numbered them). Position beats clothing colour here."""
        x1, y1, x2, y2 = bbox
        cx, h = (x1 + x2) / 2.0, max(y2 - y1, 1.0)
        best, best_d = None, float("inf")
        for tid, (key, (px1, py1, px2, py2), pts, n) in seen.items():
            gap = ts - pts
            # skip: still visible, too old, a flicker track, or that person is visible on another track
            if tid in active or gap <= 0 or gap > max_gap or n < min_obs or key in busy_keys:
                continue
            d = ((cx - (px1 + px2) / 2.0) ** 2 + (y2 - py2) ** 2) ** 0.5
            if d <= h * (0.5 + 1.0 * gap) and d < best_d:
                best, best_d = key, d
        return best

    def update(self, persons, timestamp: float, camera_id: str = "cam", zone_map=None, frame=None) -> list[Alert]:
        """persons: objects with .track_id, .bbox (x1,y1,x2,y2), .keypoints (or None)."""
        zm = zone_map or self.zone_map
        has_exit = any(z.kind == "exit" for z in zm.zones)
        r = self.rules
        alerts: list[Alert] = []
        observations: list[Observation] = []
        keyed = []
        active = frozenset(p.track_id for p in persons if p.track_id is not None)
        seen = self._local_seen.setdefault(camera_id, {})
        busy = {seen[t][0] for t in active if t in seen}  # people already visible on a known track
        # known tracks first, so new ones cannot steal an identity that is visible this frame
        for p in sorted(persons, key=lambda q: q.track_id not in seen):
            key = None if p.track_id is None else self.key_for(camera_id, p.track_id, frame, p.bbox, timestamp,
                                                               active, busy)
            keyed.append((p, key))
        for tid in [t for t, v in seen.items() if timestamp - v[2] > 30]:
            del seen[tid]

        with self._lock:
            if self.registry is not None:
                for old, new in self.registry.pop_merges():
                    if old in self.tracks:
                        src = self.tracks.pop(old)
                        if new in self.tracks:
                            tgt = self.tracks[new]
                            if (src.first_seen - tgt.last_seen > r.new_visit_seconds and tgt.path
                                    and tgt.path[-1] == "exit" and not tgt.is_staff):
                                tgt.start_new_visit(src.first_seen)  # earlier visit is over
                            tgt.merge(src)
                        else:
                            src.track_id = new
                            self.tracks[new] = src

            located = []
            for p, key in keyed:
                x1, y1, x2, y2 = p.bbox
                located.append((p, key, zm.kinds_at((x1 + x2) / 2.0, y2)))  # floor = bottom-centre of the box
            # Queue: when several shoppers stand in the checkout zone, only the one closest to the cashier
            # (staff zone) is being served; time spent further back in the queue is not "paying".
            front = None
            if r.queue_aware and any(z.kind == "staff" for z in zm.zones):
                at_till = [(zm.distance_to("staff", (p.bbox[0] + p.bbox[2]) / 2.0, p.bbox[3]), key)
                           for p, key, kinds in located if key is not None and "checkout" in kinds
                           and not (self.tracks.get(key) and self.tracks[key].is_staff)]
                if at_till:
                    front = min(at_till)[1]

            for p, key, kinds in located:
                x1, y1, x2, y2 = p.bbox
                observations.append(Observation(p, key, kinds))
                if key is None:
                    continue
                st = self.tracks.get(key)
                if st is None:
                    st = self.tracks[key] = TrackState(key, timestamp, timestamp)
                dt = timestamp - st.last_seen
                if dt > r.new_visit_seconds and st.path and st.path[-1] == "exit" and not st.is_staff:
                    st.start_new_visit(timestamp)
                if dt < 0 or dt > r.max_gap_seconds:
                    dt = 0.0
                st.last_seen = max(st.last_seen, timestamp)
                st.last_camera, st.last_bbox = camera_id, tuple(map(float, p.bbox))
                body_h = max(y2 - y1, 1.0)
                st.last_near_exit = has_exit and zm.distance_to("exit", (x1 + x2) / 2.0, y2) <= r.near_exit_ratio * body_h
                if camera_id not in st.cameras:
                    st.cameras.append(camera_id)

                for kind in ("shelf", "checkout", "exit"):
                    if kind in kinds:
                        st.note_zone(kind)
                if "shelf" in kinds:
                    st.shelf_seconds += dt
                    st.last_shelf_ts = timestamp
                if "checkout" in kinds and (front is None or key == front):
                    st.checkout_seconds += dt
                if "staff" in kinds:
                    st.staff_zone_seconds += dt
                    if st.staff_zone_seconds >= r.staff_seconds and not st.is_staff:
                        st.is_staff = True
                        if self.registry is not None:
                            self.registry.block(key)
                if "exit" in kinds:
                    st.exit_seconds += dt
                elif has_exit:  # only a camera that can see the door may reset the exit timer
                    st.exit_seconds = 0.0

                near_shelf = "shelf" in kinds or timestamp - st.last_shelf_ts <= r.conceal_window_seconds
                if (st.visited_shelf and near_shelf and "checkout" not in kinds
                        and hand_at_hip(getattr(p, "keypoints", None), p.bbox)):
                    st.conceal_seconds += dt
                    if st.conceal_seconds >= r.conceal_seconds:
                        st.concealed = True

                alert = self._check(st, timestamp, p.bbox, "exit" in kinds, camera_id)
                if alert:
                    alerts.append(alert)

            if r.alert_on_vanish:
                seen_now = {k for _, k in keyed if k is not None}
                for st in self.tracks.values():
                    if (st.track_id not in seen_now and st.last_camera == camera_id and st.last_near_exit
                            and timestamp - st.last_seen >= r.vanish_seconds):
                        alert = self._check(st, timestamp, st.last_bbox, True, camera_id, vanished=True)
                        if alert:
                            alerts.append(alert)
            self.last_observations[camera_id] = observations
            self._expire(timestamp)
        return alerts

    def needs_shelf_evidence(self, key: int, ts: float, every: float = 1.0) -> bool:
        st = self.tracks.get(key)
        return st is not None and not st.alerted and ts - st.shelf_evidence_ts >= every

    def set_shelf_evidence(self, key: int, camera_name: str, jpeg: bytes, ts: float) -> None:
        with self._lock:
            st = self.tracks.get(key)
            if st is not None:
                st.shelf_evidence = (camera_name, jpeg)
                st.shelf_evidence_ts = ts

    def _check(self, st: TrackState, ts: float, bbox, in_exit: bool, camera_id: str,
               vanished: bool = False) -> Optional[Alert]:
        r = self.rules
        if st.alerted or st.is_staff or not in_exit or (not vanished and st.exit_seconds < r.min_exit_seconds):
            return None
        took_item = st.shelf_seconds >= r.min_shelf_seconds
        paid = st.checkout_seconds >= r.min_checkout_seconds
        if not took_item:
            return None
        if paid:
            if not (r.alert_concealed_even_if_paid and st.concealed):
                return None
            st.alerted = True
            return Alert(st.track_id, ts, "low", "To'lagan, lekin javon oldida narsani cho'ntak/sumkaga "
                         "yashirgandek harakat qilgan — videoni tekshiring", round(st.shelf_seconds, 1),
                         round(st.checkout_seconds, 1), True, tuple(map(float, bbox)), camera_id, list(st.cameras),
                         st.shelf_evidence)
        if r.require_concealment and not st.concealed:
            return None
        st.alerted = True
        if "checkout" in st.path:
            severity = "high" if st.concealed else "medium"
            reason = "Javondan narsa olib kassaga keldi, lekin to'lamasdan chiqib ketdi"
        elif st.concealed:
            severity = "high"
            reason = "Javondan narsa oldi, yashirgandek harakat qildi va kassadan o'tmay chiqdi"
        else:
            severity = "medium"
            reason = "Javon oldida turdi va kassadan o'tmay chiqishga yo'naldi"
        if vanished:
            reason += " (eshik yonida ko'zdan g'oyib bo'ldi)"
        return Alert(st.track_id, ts, severity, reason, round(st.shelf_seconds, 1),
                     round(st.checkout_seconds, 1), st.concealed, tuple(map(float, bbox)),
                     camera_id, list(st.cameras), st.shelf_evidence)

    def _expire(self, now: float) -> None:
        ttl = self.rules.track_ttl_seconds
        for tid in [t for t, s in self.tracks.items() if now - s.last_seen > ttl]:
            del self.tracks[tid]
