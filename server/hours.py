"""Store opening hours: outside them the cameras are not read at all (zero CPU, zero traffic)."""
from __future__ import annotations

import os
import re
from datetime import datetime
from zoneinfo import ZoneInfo

TZ = ZoneInfo(os.environ.get("SHOP_TZ", "Asia/Tashkent"))
_RE = re.compile(r"^\s*(\d{1,2})(?::(\d{2}))?\s*-\s*(\d{1,2})(?::(\d{2}))?\s*$")


def parse_hours(text: str) -> tuple[int, int]:
    """'08-23' / '8:30-22:00' / '20-06' (overnight) -> (open_minute, close_minute). Raises ValueError."""
    m = _RE.match(text or "")
    if not m:
        raise ValueError("format: 08-23 yoki 8:30-22:00")
    h1, m1, h2, m2 = int(m[1]), int(m[2] or 0), int(m[3]), int(m[4] or 0)
    if not (0 <= h1 <= 24 and 0 <= h2 <= 24 and m1 < 60 and m2 < 60):
        raise ValueError("soat 0–24 oralig'ida bo'lishi kerak")
    a, b = h1 * 60 + m1, h2 * 60 + m2
    if a == b:
        raise ValueError("ochilish va yopilish vaqti bir xil")
    return a, b


def is_open(work_hours: str | None, now: datetime | None = None) -> bool:
    """No hours set -> always open (24/7)."""
    if not work_hours:
        return True
    try:
        a, b = parse_hours(work_hours)
    except ValueError:
        return True
    now = now or datetime.now(TZ)
    t = now.hour * 60 + now.minute
    return a <= t < b if a < b else (t >= a or t < b)   # overnight shops, e.g. 20-06
