"""HTTPS endpoints for the Telegram Mini App (drawing zones on the phone).

    uvicorn server.webapp:create_app --factory --host 0.0.0.0 --port 8000

Every API call carries Telegram's signed `initData`; the signature is checked with the
bot token, so a user can only open cameras of their own store (or their own test video).
"""
from __future__ import annotations

import hashlib
import hmac
import json
import time
from pathlib import Path
from urllib.parse import parse_qsl

import cv2
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel

from app.zones import ZONE_KINDS, Zone, ZoneMap

from .db import REQUIRED_ZONES, Database, missing_zone_hint, store_zone_summary
from .settings import Settings, load_settings
from .telegram import Telegram, TelegramError
from .worker import media_dir

HERE = Path(__file__).resolve().parent


def verify_init_data(init_data: str, bot_token: str, max_age: float = 86400) -> dict:
    """Validates Telegram WebApp initData. Returns the user dict or raises ValueError."""
    pairs = dict(parse_qsl(init_data, keep_blank_values=True))
    received = pairs.pop("hash", None)
    if not received:
        raise ValueError("hash yo'q")
    check = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
    secret = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    if not hmac.compare_digest(hmac.new(secret, check.encode(), hashlib.sha256).hexdigest(), received):
        raise ValueError("imzo noto'g'ri")
    if time.time() - float(pairs.get("auth_date", 0)) > max_age:
        raise ValueError("eskirgan")
    return json.loads(pairs.get("user", "{}"))


class ZoneIn(BaseModel):
    name: str
    kind: str
    points: list[list[float]]


class ZonesIn(BaseModel):
    zones: list[ZoneIn]


def _anthropic(api_key: str):
    import anthropic
    return anthropic.Anthropic(api_key=api_key, timeout=120)


def create_app(settings: Settings | None = None, db: Database | None = None, tg: Telegram | None = None,
               ai_client=None) -> FastAPI:
    s = settings or load_settings()
    ai_calls: dict[tuple, list[float]] = {}     # (kind, id) -> call times, for the hourly limit
    db = db or Database(s.db_path)
    tg = tg or Telegram(s.bot_token, s.telegram_api)
    app = FastAPI(title="Camera AI", docs_url=None, redoc_url=None)

    def user_id(init_data: str | None) -> int:
        try:
            return int(verify_init_data(init_data or "", s.bot_token)["id"])
        except (ValueError, KeyError, TypeError):
            raise HTTPException(401, "Telegram orqali oching")

    def target(kind: str, tid: int, uid: int) -> dict:
        if kind == "camera":
            cam = db.camera(tid)
            if cam and (db.is_owner(uid, cam["store_id"]) or s.is_admin(uid)):
                return {"kind": kind, "id": tid, "name": cam["name"], "zones_json": cam["zones_json"],
                        "store_id": cam["store_id"],
                        "frame": media_dir(s) / "frames" / f"{tid}.jpg"}
        elif kind == "test":
            t = db.test(tid)
            if t and (t["chat_id"] == uid or s.is_admin(uid)):
                return {"kind": kind, "id": tid, "name": "Sinov videosi", "zones_json": t["zones_json"],
                        "frame": media_dir(s) / "frames" / f"test{tid}.jpg", "status": t["status"]}
        raise HTTPException(404, "Topilmadi")

    @app.get("/healthz")
    def health():
        return {"ok": True}

    @app.get("/app", response_class=HTMLResponse)
    def miniapp():
        return (HERE / "miniapp.html").read_text(encoding="utf-8")

    @app.get("/api/{kind}/{tid}")
    def info(kind: str, tid: int, x_init_data: str | None = Header(None)):
        t = target(kind, tid, user_id(x_init_data))
        out = {"name": t["name"], "zones": json.loads(t["zones_json"] or "{}").get("zones", []),
               "has_frame": Path(t["frame"]).exists(), "store": None, "ai": bool(s.anthropic_api_key)}
        if kind == "camera":   # zones on the store's OTHER cameras count too
            others = [c for c in db.cameras(t["store_id"]) if c["id"] != tid]
            out["store"] = {"labels": REQUIRED_ZONES, "other_cameras": store_zone_summary(others)}
        return out

    @app.post("/api/{kind}/{tid}/ai-zones")
    def ai_zones(kind: str, tid: int, x_init_data: str | None = Header(None)):
        """Zones proposed by AI for this frame. Not saved: the owner confirms them in the Mini App."""
        from .ai_zones import AIZonesError, suggest_zones
        t = target(kind, tid, user_id(x_init_data))
        if not s.anthropic_api_key:
            raise HTTPException(503, "AI zonalar yoqilmagan")
        recent = [x for x in ai_calls.get((kind, tid), []) if time.time() - x < 3600]
        if len(recent) >= s.ai_zones_per_hour:
            raise HTTPException(429, "Bu kamera uchun AI bir soatda ko'pi bilan "
                                     f"{s.ai_zones_per_hour} marta chizadi. Keyinroq urinib ko'ring.")
        frame = cv2.imread(str(t["frame"])) if Path(t["frame"]).exists() else None
        if frame is None:
            raise HTTPException(404, "Kadr yo'q")
        ai_calls[(kind, tid)] = recent + [time.time()]
        try:
            return suggest_zones(frame, ai_client or _anthropic(s.anthropic_api_key))
        except AIZonesError as e:
            raise HTTPException(502, str(e))

    @app.get("/api/{kind}/{tid}/frame")
    def frame(kind: str, tid: int, x_init_data: str | None = Header(None)):
        t = target(kind, tid, user_id(x_init_data))
        if not Path(t["frame"]).exists():
            raise HTTPException(404, "Kadr yo'q")
        return FileResponse(t["frame"], media_type="image/jpeg", headers={"Cache-Control": "no-store"})

    @app.put("/api/{kind}/{tid}/zones")
    def save(kind: str, tid: int, body: ZonesIn, x_init_data: str | None = Header(None)):
        uid = user_id(x_init_data)
        t = target(kind, tid, uid)
        try:
            zm = ZoneMap([Zone(z.name, z.kind, [tuple(p) for p in z.points]) for z in body.zones])
        except ValueError as e:
            raise HTTPException(400, f"{e}. Turlar: {ZONE_KINDS}")
        kinds = {z.kind for z in zm.zones}
        data = zm.to_dict()
        warning = None
        if kind == "camera":
            db.set_zones(tid, data)
            note = "Zonalar saqlandi. Tahlil 10–20 soniyada yangilanadi."
            warning = missing_zone_hint(store_zone_summary(db.cameras(t["store_id"])))
            if warning:
                note += "\n\n⚠️ " + warning
        else:
            if "shelf" not in kinds or "exit" not in kinds:
                raise HTTPException(400, "Sinov uchun kamida JAVON va CHIQISH zonasi kerak")
            if t.get("status") == "expired":
                raise HTTPException(410, "Video 24 soatdan keyin o'chirilgan. Videoni botga qayta yuboring.")
            if t.get("status") not in ("waiting_zones", "done", "failed"):
                raise HTTPException(409, "Tahlil allaqachon ketmoqda")
            db.ex("UPDATE tests SET zones_json=?, status='queued' WHERE id=?", json.dumps(data), tid)
            note = "Zonalar saqlandi, tahlil navbatga qo'yildi. Natija shu chatga keladi."
        try:
            tg.send_message(uid, "✅ " + note)
        except TelegramError:
            pass
        return {"ok": True, "note": note, "warning": warning}

    return app
