"""Builds a live video source for a camera row (RTSP, EZVIZ cloud, or a looping file for demos)."""
from __future__ import annotations

import time
from typing import Iterator
from urllib.parse import quote

import cv2
import numpy as np

from app.stream import RtspSource

from .crypto import Vault
from .settings import Settings

BRANDS = {
    # sub stream (low resolution) is enough for analysis and costs less bandwidth/CPU
    "hikvision": "rtsp://{u}:{p}@{host}:{port}/Streaming/Channels/{ch}02",
    "dahua": "rtsp://{u}:{p}@{host}:{port}/cam/realmonitor?channel={ch}&subtype=1",
}


def build_rtsp_url(brand: str, host: str, user: str, password: str, channel: int = 1, port: int = 554) -> str:
    return BRANDS[brand].format(u=quote(user, safe=""), p=quote(password, safe=""), host=host.strip(),
                                port=int(port), ch=int(channel))


def mask_url(url: str) -> str:
    """rtsp://admin:secret@1.2.3.4/... -> rtsp://admin:***@1.2.3.4/..."""
    if "@" in url and "://" in url:
        scheme, rest = url.split("://", 1)
        cred, host = rest.split("@", 1)
        user = cred.split(":", 1)[0]
        return f"{scheme}://{user}:***@{host}"
    return url


class LoopingFileSource:
    """Plays a video file in real time, forever. Used for demo/test cameras."""

    def __init__(self, path: str, target_fps: float = 5.0):
        self.path, self.fps = path, target_fps
        self._stop = False

    def frames(self) -> Iterator[tuple[int, float, np.ndarray]]:
        i = 0
        while not self._stop:
            cap = cv2.VideoCapture(self.path)
            if not cap.isOpened():
                raise RuntimeError(f"Videoni ochib bo'lmadi: {self.path}")
            native = cap.get(cv2.CAP_PROP_FPS) or 25.0
            step = max(1, round(native / self.fps))
            raw, t0 = 0, time.time()
            while not self._stop:
                ok, frame = cap.read()
                if not ok:
                    break
                if raw % step == 0:
                    delay = t0 + raw / native - time.time()
                    if delay > 0:
                        time.sleep(delay)
                    yield i, time.time(), frame
                    i += 1
                raw += 1
            cap.release()

    def stop(self) -> None:
        self._stop = True


def open_camera(cam: dict, vault: Vault, settings: Settings, fps: float | None = None):
    fps = fps or settings.analysis_fps
    if cam["kind"] == "rtsp":
        return RtspSource(vault.decrypt(cam["url_enc"]), fps)
    if cam["kind"] == "file":
        return LoopingFileSource(vault.decrypt(cam["url_enc"]), fps)
    if cam["kind"] == "ezviz":
        from app.connectors.ezviz import EzvizClient, EzvizSource
        if not settings.ezviz_app_key:
            raise RuntimeError("EZVIZ_APP_KEY sozlanmagan")
        client = EzvizClient(settings.ezviz_app_key, settings.ezviz_app_secret, settings.ezviz_base)
        return EzvizSource(client, cam["serial"], cam["channel"] or 1, vault.decrypt(cam["code_enc"]), fps)
    raise ValueError(f"Noma'lum kamera turi: {cam['kind']}")


def _grab_with_timeout(url: str, timeout: float = 6.0):
    """A single decoded frame from an RTSP/HTTP/file URL within `timeout` seconds, else None."""
    import threading

    box: dict = {}

    def run():
        try:
            cap = cv2.VideoCapture(url, cv2.CAP_FFMPEG)
            for _ in range(30):     # skip grey frames before the first keyframe
                ok, f = cap.read()
                if not ok:
                    break
                box["frame"] = f
                if f.std() > 3:
                    break
            cap.release()
        except Exception:  # noqa: BLE001
            pass

    th = threading.Thread(target=run, daemon=True)
    th.start()
    th.join(timeout)
    return box.get("frame")


def grab_frame(cam: dict, vault: Vault, settings: Settings, timeout: float = 20.0) -> np.ndarray:
    """Connects once and returns a single frame (used for 'test connection' and zone drawing)."""
    import threading

    result: dict = {}

    def run():
        try:
            if cam["kind"] == "rtsp":
                cap = cv2.VideoCapture(vault.decrypt(cam["url_enc"]), cv2.CAP_FFMPEG)
            elif cam["kind"] == "file":
                cap = cv2.VideoCapture(vault.decrypt(cam["url_enc"]))
            else:
                src = open_camera(cam, vault, settings, fps=1)
                for _, _, f in src.frames():
                    result["frame"] = f
                    break
                src.stop()
                return
            for _ in range(30):  # first frames of a stream can be grey/corrupt until a keyframe
                ok, f = cap.read()
                if ok:
                    result["frame"] = f
                    if f.std() > 3:
                        break
            cap.release()
        except Exception as e:  # noqa: BLE001
            result["error"] = str(e)

    th = threading.Thread(target=run, daemon=True)
    th.start()
    th.join(timeout)
    if "frame" in result:
        return result["frame"]
    raise RuntimeError(result.get("error") or "Kameradan kadr kelmadi (manzil, login/parol yoki tarmoqni tekshiring)")
