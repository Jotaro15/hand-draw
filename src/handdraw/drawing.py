"""The drawing itself: a list of strokes, each stroke being a list of points."""

from dataclasses import dataclass, field

DEFAULT_COLOR = (255, 0, 0)  # blue (BGR)
DEFAULT_THICKNESS = 5  # in pixels


@dataclass(frozen=True)
class Point:
    """A position in the image, between 0 and 1 on both axes (like a hand landmark).

    Using relative positions keeps the drawing independent of the image size.
    """

    x: float
    y: float


@dataclass
class Stroke:
    """A line drawn without lifting the pen."""

    color: tuple[int, int, int]
    thickness: int
    points: list[Point] = field(default_factory=list)


class Drawing:
    """All the strokes drawn so far, from the oldest to the newest."""

    def __init__(self) -> None:
        self.strokes: list[Stroke] = []
        self._current: Stroke | None = None
        self._undone: list[Stroke] = []

    @property
    def can_undo(self) -> bool:
        """True if there is a stroke to remove."""
        return bool(self.strokes)

    @property
    def can_redo(self) -> bool:
        """True if a stroke that was removed can be put back."""
        return bool(self._undone)

    @property
    def is_drawing(self) -> bool:
        """True while a stroke is in progress, that is while the pen is down."""
        return self._current is not None

    def start_stroke(
        self,
        point: Point,
        color: tuple[int, int, int] = DEFAULT_COLOR,
        thickness: int = DEFAULT_THICKNESS,
    ) -> None:
        """Put the pen down at the given point, which starts a new stroke."""
        self._current = Stroke(color, thickness, [point])
        self.strokes.append(self._current)
        self._undone.clear()  # a new stroke replaces what was undone

    def add_point(self, point: Point) -> None:
        """Move the pen to the given point. Does nothing if the pen is up."""
        if self._current is not None:
            self._current.points.append(point)

    def end_stroke(self) -> None:
        """Lift the pen. The stroke stays in the drawing."""
        self._current = None

    def undo(self) -> None:
        """Remove the newest stroke, which redo can put back. Does nothing if empty."""
        if self.strokes:
            self._undone.append(self.strokes.pop())
            self._current = None

    def redo(self) -> None:
        """Put back the stroke removed by the last undo. Does nothing if there is none."""
        if self._undone:
            self.strokes.append(self._undone.pop())

    def clear(self) -> None:
        """Erase everything. This cannot be undone."""
        self.strokes.clear()
        self._undone.clear()
        self._current = None
