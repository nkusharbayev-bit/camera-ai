"""Daily SQLite backup to DATA_DIR/backups (keeps the last 14).

    python -m server.backup            # runs forever, once a day
"""
from __future__ import annotations

import logging
import sqlite3
import time

from .settings import load_settings

log = logging.getLogger("backup")


def backup_once(keep: int = 14) -> str:
    s = load_settings()
    out_dir = s.data_dir / "backups"
    out_dir.mkdir(parents=True, exist_ok=True)
    dest = out_dir / f"camera_ai-{time.strftime('%Y%m%d')}.db"
    src = sqlite3.connect(s.db_path)
    dst = sqlite3.connect(dest)
    with dst:
        src.backup(dst)
    src.close()
    dst.close()
    for old in sorted(out_dir.glob("camera_ai-*.db"))[:-keep]:
        old.unlink()
    return str(dest)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s backup %(levelname)s %(message)s")
    while True:
        try:
            if load_settings().db_path.exists():
                log.info("Zaxira: %s", backup_once())
        except Exception:  # noqa: BLE001
            log.exception("Zaxira xatosi")
        time.sleep(86400)


if __name__ == "__main__":
    main()
