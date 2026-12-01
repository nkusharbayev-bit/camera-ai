"""Minimal synchronous Telegram Bot API client."""
from __future__ import annotations

import json
import logging
import time
from pathlib import Path

import httpx

log = logging.getLogger(__name__)


class TelegramError(RuntimeError):
    pass


class Telegram:
    def __init__(self, token: str, api_base: str = "https://api.telegram.org", client: httpx.Client | None = None):
        self.token = token
        self.api_base = api_base.rstrip("/")
        self.base = f"{self.api_base}/bot{token}"
        self.client = client or httpx.Client(timeout=httpx.Timeout(60, connect=15))

    def call(self, method: str, files: dict | None = None, retries: int = 3, **params) -> dict | list | bool:
        clean = {k: v for k, v in params.items() if v is not None}
        last = None
        for attempt in range(retries):
            try:
                if files:
                    data = {k: json.dumps(v) if isinstance(v, (dict, list)) else str(v) for k, v in clean.items()}
                    opened = {k: (Path(p).name, open(p, "rb")) for k, p in files.items()}
                    try:
                        r = self.client.post(f"{self.base}/{method}", data=data, files=opened)
                    finally:
                        for _, fh in opened.values():
                            fh.close()
                else:
                    r = self.client.post(f"{self.base}/{method}", json=clean)
                body = r.json()
                if body.get("ok"):
                    return body.get("result")
                if r.status_code == 429:
                    time.sleep(float(body.get("parameters", {}).get("retry_after", 2)))
                    continue
                raise TelegramError(f"{method}: {body.get('description', r.text[:200])}")
            except (httpx.TransportError, ValueError) as e:
                last = e
                time.sleep(1.5 * (attempt + 1))
        raise TelegramError(f"{method}: {last}")

    # convenience wrappers
    def send_message(self, chat_id, text: str, reply_markup: dict | None = None, **kw):
        return self.call("sendMessage", chat_id=chat_id, text=text, reply_markup=reply_markup, **kw)

    def send_photo(self, chat_id, path: str | Path, caption: str | None = None, reply_markup: dict | None = None):
        return self.call("sendPhoto", files={"photo": path}, chat_id=chat_id, caption=caption,
                         reply_markup=reply_markup)

    def send_video(self, chat_id, path: str | Path, caption: str | None = None):
        return self.call("sendVideo", files={"video": path}, chat_id=chat_id, caption=caption,
                         supports_streaming=True)

    def answer_callback(self, callback_id: str, text: str | None = None):
        return self.call("answerCallbackQuery", callback_query_id=callback_id, text=text)

    def download(self, file_id: str, dest: Path) -> Path:
        info = self.call("getFile", file_id=file_id)
        url = f"{self.api_base}/file/bot{self.token}/{info['file_path']}"
        dest.parent.mkdir(parents=True, exist_ok=True)
        with self.client.stream("GET", url) as r:
            r.raise_for_status()
            with open(dest, "wb") as fh:
                for chunk in r.iter_bytes():
                    fh.write(chunk)
        return dest
