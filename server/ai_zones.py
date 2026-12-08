"""Zones drawn by AI: one camera frame -> Claude (vision) -> floor polygons for shelf / checkout /
staff (cashier) / exit. The owner then confirms or edits them in the Mini App; nothing is saved here.

Needs ANTHROPIC_API_KEY. One call per camera, a few cents.
"""
from __future__ import annotations

import base64
import json
import logging
import math

import cv2
import numpy as np

log = logging.getLogger(__name__)

MODEL = "claude-opus-5-5"
KINDS = {"shelf": "Javon", "checkout": "Kassa", "staff": "Xodim", "exit": "Chiqish"}
# Claude 4.7+ processes images up to 2576 px long edge / 4784 visual tokens without resizing.
MAX_EDGE, MAX_TOKENS = 2576, 4784

SCHEMA = {
    "type": "object",
    "properties": {
        "zones": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "kind": {"type": "string", "enum": list(KINDS)},
                    "name": {"type": "string"},
                    "points": {"type": "array", "items": {"type": "array", "items": {"type": "number"}}},
                },
                "required": ["kind", "name", "points"],
                "additionalProperties": False,
            },
        },
        "not_visible": {"type": "array", "items": {"type": "string", "enum": list(KINDS)}},
        "note": {"type": "string"},
    },
    "required": ["zones", "not_visible", "note"],
    "additionalProperties": False,
}

PROMPT = """This is a frame from a shop's security camera. A theft-detection system tracks each person by the
point where their FEET touch the floor. Draw floor zones for it, in absolute pixel coordinates of this
{w}x{h} image (origin top-left, x to the right, y down).

Zone kinds:
- shelf: the FLOOR strip directly in front of shelves, fridges or display stands where a customer stands to take
  goods. Not the shelf itself. One zone per separate shelf area.
- checkout: the FLOOR where a customer stands at the counter / till to pay (the customer side of the counter).
- staff: where the cashier or seller sits or stands (behind the counter, or their chair).
- exit: the FLOOR just inside the entrance/exit door that people walk through to leave.

Rules:
- Each zone is a polygon of 4-8 points, covering floor that is visible in the image.
- Only draw what you can actually see. If a kind is not visible in this camera, leave it out and list it in
  not_visible (a shop has several cameras; another camera may show it).
- Zones should not overlap. Prefer slightly generous zones over thin ones.
- name: short Uzbek label, e.g. "Javon 1", "Kassa", "Kassir", "Eshik".
- note: one short sentence in Uzbek for the shop owner about anything uncertain (or an empty string)."""


def _resized_size(width: int, height: int) -> tuple[int, int]:
    """The size Claude processes the image at (see claude-api vision-coordinates)."""
    def fits(w, h):
        return (math.ceil(w / 28) * 28 <= MAX_EDGE and math.ceil(h / 28) * 28 <= MAX_EDGE
                and math.ceil(w / 28) * math.ceil(h / 28) <= MAX_TOKENS)
    if fits(width, height):
        return width, height
    if height > width:
        h, w = _resized_size(height, width)
        return w, h
    aspect = width / height
    lo, hi = 1, width
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        if fits(mid, max(round(mid / aspect), 1)):
            lo = mid
        else:
            hi = mid
    return lo, max(round(lo / aspect), 1)


class AIZonesError(RuntimeError):
    pass


def validate(data: dict, width: int, height: int) -> dict:
    """Keeps only usable polygons inside the frame; returns {zones, not_visible, note}."""
    zones = []
    counts: dict[str, int] = {}
    for z in data.get("zones") or []:
        kind = z.get("kind")
        if kind not in KINDS:
            continue
        pts = []
        for p in z.get("points") or []:
            if isinstance(p, (list, tuple)) and len(p) == 2:
                x = min(max(float(p[0]), 0.0), width - 1.0)
                y = min(max(float(p[1]), 0.0), height - 1.0)
                pts.append([round(x, 1), round(y, 1)])
        if len(pts) < 3:
            continue
        area = abs(cv2.contourArea(np.array(pts, np.float32)))
        if area < 0.002 * width * height:      # degenerate / sliver
            continue
        counts[kind] = counts.get(kind, 0) + 1
        name = (str(z.get("name") or "").strip()[:30]
                or (KINDS[kind] + (f" {counts[kind]}" if counts[kind] > 1 else "")))
        zones.append({"name": name, "kind": kind, "points": pts})
    present = {z["kind"] for z in zones}
    missing = [k for k in KINDS if k not in present]
    return {"zones": zones, "not_visible": missing, "note": str(data.get("note") or "")[:300]}


def suggest_zones(frame: np.ndarray, client=None) -> dict:
    """frame (BGR) -> {"zones": [...], "not_visible": [...], "note": str} in the frame's own pixels."""
    import anthropic

    client = client or anthropic.Anthropic()
    h0, w0 = frame.shape[:2]
    w, h = _resized_size(w0, h0)
    img = frame if (w, h) == (w0, h0) else cv2.resize(frame, (w, h), interpolation=cv2.INTER_AREA)
    jpeg = base64.standard_b64encode(cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 88])[1].tobytes()).decode()
    try:
        response = client.beta.messages.create(
            model=MODEL,
            max_tokens=16000,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",                       # on a policy decline, retry on a fallback model
            output_config={"effort": "medium", "format": {"type": "json_schema", "schema": SCHEMA}},
            messages=[{"role": "user", "content": [
                {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": jpeg}},
                {"type": "text", "text": PROMPT.format(w=w, h=h)},
            ]}],
        )
    except anthropic.AuthenticationError as e:
        raise AIZonesError("AI kaliti (ANTHROPIC_API_KEY) noto'g'ri") from e
    except anthropic.RateLimitError as e:
        raise AIZonesError("AI hozir band, birozdan keyin qayta urinib ko'ring") from e
    except anthropic.APIConnectionError as e:
        raise AIZonesError("AI serveriga ulanib bo'lmadi") from e
    except anthropic.APIStatusError as e:
        raise AIZonesError(f"AI xatosi ({e.status_code})") from e
    if response.stop_reason == "refusal":
        raise AIZonesError("AI bu rasmni tahlil qilmadi")
    text = next((b.text for b in response.content if b.type == "text"), "")
    try:
        data = json.loads(text)
    except ValueError as e:
        raise AIZonesError("AI javobini o'qib bo'lmadi") from e
    if (w, h) != (w0, h0):                         # back to the original frame's pixels
        sx, sy = w0 / w, h0 / h
        for z in data.get("zones") or []:
            z["points"] = [[p[0] * sx, p[1] * sy] for p in z.get("points") or [] if len(p) == 2]
    return validate(data, w0, h0)
