"""ByteTrack multi-object tracker, vendored from Roboflow supervision 0.25.1 (MIT License, see
LICENSE-supervision.md). Only numpy and scipy are needed."""
from .core import ByteTrack
from . import matching
from .utils import box_iou_batch

__all__ = ["ByteTrack", "matching", "box_iou_batch"]
