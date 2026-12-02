"""Painting of the strokes on top of a camera frame."""

import cv2
import numpy as np

from handdraw.drawing import Stroke


def draw_strokes(frame: np.ndarray, strokes: list[Stroke]) -> None:
    """Paint the strokes on the frame (in place), the newest ones on top."""
    height, width = frame.shape[:2]
    for stroke in strokes:
        points = [(int(point.x * width), int(point.y * height)) for point in stroke.points]
        if len(points) == 1:
            # A single point has no line, so it is painted as a dot.
            radius = max(1, stroke.thickness // 2)
            cv2.circle(frame, points[0], radius, stroke.color, -1, cv2.LINE_AA)
        else:
            line = np.array(points, dtype=np.int32)
            cv2.polylines(frame, [line], False, stroke.color, stroke.thickness, cv2.LINE_AA)
