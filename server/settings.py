"""Server settings, read from environment variables (see .env.example)."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _ids(raw: str) -> set[int]:
    return {int(x) for x in raw.replace(";", ",").split(",") if x.strip().lstrip("-").isdigit()}


@dataclass
class Settings:
    bot_token: str = ""
    admin_ids: set[int] = field(default_factory=set)
    secret_key: str = ""
    public_url: str = ""                  # https://<ip>.sslip.io — needed for the zone-drawing Mini App
    data_dir: Path = ROOT / "data" / "server"
    model_path: Path = ROOT / "models" / "pose_int8.onnx"   # INT8: ~20% faster, same alerts in tests
    motion_gate: bool = True              # skip the AI on still frames (empty shop): ~7x cheaper when idle
    telegram_api: str = "https://api.telegram.org"
    trial_days: float = 3.0
    analysis_fps: float = 5.0             # frames per second analysed per camera
    camera_imgsz: int = 640
    test_max_mb: int = 20                 # Telegram Bot API download limit
    keep_media: bool = False              # keep alert photos/clips after sending (default: delete for privacy)
    ezviz_app_key: str = ""
    ezviz_app_secret: str = ""
    ezviz_base: str = "https://open.ezvizlife.com"
    anthropic_api_key: str = ""           # enables "🪄 AI chizsin" (zones drawn by Claude) in the Mini App
    ai_zones_per_hour: int = 5            # per camera / test video, to keep API spend bounded
    poll_timeout: int = 30

    @property
    def db_path(self) -> Path:
        return self.data_dir / "camera_ai.db"

    def is_admin(self, chat_id: int | str | None) -> bool:
        try:
            return int(chat_id) in self.admin_ids
        except (TypeError, ValueError):
            return False


def load_settings() -> Settings:
    e = os.environ.get
    return Settings(
        bot_token=e("TELEGRAM_BOT_TOKEN", ""),
        admin_ids=_ids(e("ADMIN_CHAT_IDS", "")),
        secret_key=e("SECRET_KEY", ""),
        public_url=e("PUBLIC_URL", "").rstrip("/"),
        data_dir=Path(e("DATA_DIR", str(ROOT / "data" / "server"))),
        model_path=Path(e("MODEL_PATH", str(ROOT / "models" / "pose_int8.onnx"))),
        motion_gate=e("MOTION_GATE", "1") == "1",
        telegram_api=e("TELEGRAM_API", "https://api.telegram.org").rstrip("/"),
        trial_days=float(e("TRIAL_DAYS", "3")),
        analysis_fps=float(e("ANALYSIS_FPS", "5")),
        camera_imgsz=int(e("CAMERA_IMGSZ", "640")),
        keep_media=e("KEEP_MEDIA", "0") == "1",
        ezviz_app_key=e("EZVIZ_APP_KEY", ""),
        ezviz_app_secret=e("EZVIZ_APP_SECRET", ""),
        ezviz_base=e("EZVIZ_BASE", "https://open.ezvizlife.com"),
        anthropic_api_key=e("ANTHROPIC_API_KEY", ""),
        ai_zones_per_hour=int(e("AI_ZONES_PER_HOUR", "5")),
        poll_timeout=int(e("POLL_TIMEOUT", "30")),
    )
