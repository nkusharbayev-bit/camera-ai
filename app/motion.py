"""Cheap motion gate in front of the AI detector — the main lever on cost per camera.

A shop camera mostly shows an empty or still scene. The detector (the expensive part)
only needs to run when something moves. While the scene is still, the last detections
are re-used, so dwell times keep counting for a person standing still at the shelf,
and a "keep-alive" detection still runs every `idle_interval` seconds.
"""
from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np


@dataclass
class MotionGate:
    threshold: float = 0.004       # fraction of (downscaled) pixels that must change to count as motion
    pixel_delta: int = 18          # grey-level change that counts a pixel as changed
    idle_interval: float = 2.0     # run the detector at least this often even in a still scene (seconds)
    size: tuple[int, int] = (160, 90)

    def __post_init__(self) -> None:
        self._prev: np.ndarray | None = None
        self._last_run = -1e9
        self.runs = self.skips = 0

    def _small(self, frame: np.ndarray) -> np.ndarray:
        g = cv2.cvtColor(cv2.resize(frame, self.size, interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
        return cv2.GaussianBlur(g, (5, 5), 0)

    def motion(self, frame: np.ndarray) -> float:
        """Fraction of pixels that changed since the previous frame (0..1)."""
        small = self._small(frame)
        if self._prev is None:
            self._prev = small
            return 1.0
        diff = cv2.absdiff(small, self._prev)
        self._prev = small
        return float(np.count_nonzero(diff > self.pixel_delta)) / diff.size

    def should_run(self, frame: np.ndarray, ts: float) -> bool:
        moving = self.motion(frame) >= self.threshold
        if moving or ts - self._last_run >= self.idle_interval:
            self._last_run = ts
            self.runs += 1
            return True
        self.skips += 1
        return False
