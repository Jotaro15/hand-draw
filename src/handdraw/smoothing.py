"""Smoothing of the fingertip position, because hand tracking is a little shaky."""

from handdraw.drawing import Point

DEFAULT_SMOOTHING = 0.5  # share of the previous position kept at each step


class PointSmoother:
    """Average each new position with the previous smoothed one.

    This is an exponential moving average: with a smoothing of 0.5, half of the
    new position comes from the old one. The higher the smoothing, the steadier the
    line, but the more it lags behind the finger.
    """

    def __init__(self, smoothing: float = DEFAULT_SMOOTHING) -> None:
        if not 0 <= smoothing < 1:
            raise ValueError("smoothing must be at least 0 and less than 1")
        self.smoothing = smoothing
        self._last: Point | None = None

    def smooth(self, point: Point) -> Point:
        """Return the smoothed version of the given position."""
        if self._last is not None:
            keep = self.smoothing
            point = Point(
                keep * self._last.x + (1 - keep) * point.x,
                keep * self._last.y + (1 - keep) * point.y,
            )
        self._last = point
        return point

    def reset(self) -> None:
        """Forget the previous position, so that the next one is used as it is."""
        self._last = None
