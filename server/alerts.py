"""Sends alerts to the store owners' Telegram chats (photo first, then the video clip).

Privacy: once delivered, the photos and the clip are deleted from the server
(unless KEEP_MEDIA=1). The full video stream is never stored anywhere.
"""
from __future__ import annotations

import logging
import os
import queue
import shutil
import subprocess
import threading
import time
from pathlib import Path
from typing import Callable

import cv2

from app.notifier import SEVERITY_LABEL, review_keyboard

from .telegram import Telegram

log = logging.getLogger(__name__)


def alert_caption(event: dict, camera_name: str, store_name: str | None = None) -> str:
    when = time.strftime("%d.%m.%Y %H:%M:%S", time.localtime(event["created_at"]))
    head = f"⚠️ Shubhali holat #{event['id']}" + (f" — {store_name}" if store_name else "")
    shelf = f"\nJavon kamerasi: {event['shelf_camera']}" if event.get("shelf_camera") else ""
    return (f"{head}\n"
            f"Daraja: {SEVERITY_LABEL.get(event['severity'], event['severity'])}\n"
            f"Kamera: {camera_name}{shelf}\n"
            f"Vaqt: {when}\n"
            f"Sabab: {event['reason']}\n"
            f"Javonda: {event['shelf_seconds']} s · Kassada: {event['checkout_seconds']} s\n\n"
            f"Chapda — javon oldida, o'ngda — chiqishda. Videoni ko'rib, tasdiqlang.")


def combine_evidence(shelf_path: str | None, door_path: str, out_path: Path, height: int = 540) -> str:
    """Side-by-side picture: at the shelf | at the exit."""
    door = cv2.imread(door_path)
    if door is None:
        return door_path
    imgs = [door]
    if shelf_path and Path(shelf_path).exists():
        shelf = cv2.imread(shelf_path)
        if shelf is not None:
            imgs = [shelf, door]
    resized = [cv2.resize(i, (int(i.shape[1] * height / i.shape[0]), height)) for i in imgs]
    cv2.imwrite(str(out_path), cv2.hconcat(resized), [cv2.IMWRITE_JPEG_QUALITY, 85])
    return str(out_path)


def to_h264(path: str) -> str:
    """OpenCV writes mp4v, which Telegram does not play inline. Re-encode with ffmpeg if available."""
    if not shutil.which("ffmpeg"):
        return path
    out = str(Path(path).with_suffix(".h264.mp4"))
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-c:v", "libx264", "-preset", "veryfast",
                        "-crf", "27", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", out],
                       capture_output=True, timeout=120)
    return out if r.returncode == 0 and Path(out).exists() else path


def _remove(*paths) -> None:
    for p in paths:
        if p:
            try:
                os.remove(p)
            except OSError:
                pass


class AlertSender:
    """Notifier for CameraPipeline. Non-blocking: sending happens on a background thread."""

    def __init__(self, tg: Telegram, recipients: Callable[[], list[int]], store_name: str | None = None,
                 keep_media: bool = False, buttons: bool = True):
        self.tg = tg
        self.recipients = recipients
        self.store_name = store_name
        self.keep_media = keep_media
        self.buttons = buttons
        self.sent: list[int] = []
        self._q: queue.Queue = queue.Queue()
        threading.Thread(target=self._run, daemon=True).start()

    def send_photo(self, event: dict, camera_name: str) -> None:
        self._q.put(("photo", event, camera_name))

    def send_clip(self, event: dict, camera_name: str) -> None:
        self._q.put(("clip", event, camera_name))

    def wait(self, timeout: float = 120) -> None:
        end = time.time() + timeout
        while self._q.unfinished_tasks and time.time() < end:
            time.sleep(0.1)

    def _run(self) -> None:
        while True:
            kind, event, cam = self._q.get()
            try:
                chats = self.recipients()
                if kind == "photo":
                    self._photo(event, cam, chats)
                else:
                    self._clip(event, chats)
            except Exception:
                log.exception("Signalni yuborishda xato (hodisa #%s)", event.get("id"))
            finally:
                self._q.task_done()

    def _photo(self, event: dict, cam: str, chats: list[int]) -> None:
        door = event.get("snapshot_path")
        if not door:
            return
        combined = combine_evidence(event.get("shelf_snapshot_path"), door,
                                    Path(door).with_name(f"event_{event['id']}_combined.jpg"))
        markup = review_keyboard(event["id"]) if self.buttons else None
        for chat in chats:
            self.tg.send_photo(chat, combined, alert_caption(event, cam, self.store_name), markup)
        self.sent.append(event["id"])
        if not self.keep_media:
            _remove(door, event.get("shelf_snapshot_path"), combined if combined != door else None)

    def _clip(self, event: dict, chats: list[int]) -> None:
        clip = event.get("clip_path")
        if not clip or not Path(clip).exists():
            return
        playable = to_h264(clip)
        for chat in chats:
            self.tg.send_video(chat, playable, f"🎥 Hodisa #{event['id']} videosi")
        if not self.keep_media:
            _remove(clip, playable if playable != clip else None)
