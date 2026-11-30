"""The five fingers and where their joints are in the MediaPipe hand model."""

from enum import Enum

from handdraw.hand_tracker import Landmark


class Finger(Enum):
    """A finger of the hand, with the indexes of its tip and of its middle joint.

    The middle joint is the one just below the tip for the thumb, and the
    one in the middle of the finger for the four others.
    """

    THUMB = ("Thumb", 4, 3)
    INDEX = ("Index", 8, 6)
    MIDDLE = ("Middle", 12, 10)
    RING = ("Ring", 16, 14)
    LITTLE = ("Little", 20, 18)

    def __init__(self, label: str, tip_index: int, middle_index: int) -> None:
        self.label = label
        self.tip_index = tip_index
        self.middle_index = middle_index

    def tip(self, landmarks: list[Landmark]) -> Landmark:
        """Return the landmark at the tip of this finger."""
        return landmarks[self.tip_index]

    def middle(self, landmarks: list[Landmark]) -> Landmark:
        """Return the landmark at the middle joint of this finger."""
        return landmarks[self.middle_index]


DEFAULT_FINGER = Finger.INDEX
