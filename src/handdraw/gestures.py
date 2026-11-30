"""Hand gestures: is the chosen finger pointing, so that the pen is down?"""

import math

from handdraw.fingers import Finger
from handdraw.hand_tracker import Landmark

WRIST_INDEX = 0
LITTLE_BASE_INDEX = 17  # base of the little finger, used as a reference for the thumb


def distance(first: Landmark, second: Landmark) -> float:
    """Return the distance between two landmarks, in image coordinates."""
    return math.hypot(first.x - second.x, first.y - second.y)


def is_finger_extended(finger: Finger, landmarks: list[Landmark]) -> bool:
    """Tell whether the finger is stretched out rather than folded.

    A stretched finger has its tip farther from the palm than its middle joint,
    whereas a folded finger brings its tip back towards the palm. Comparing
    distances works whichever way the hand is turned.

    The four fingers are measured from the wrist. The thumb moves sideways, so it
    is measured from the base of the little finger instead.
    """
    if finger is Finger.THUMB:
        reference = landmarks[LITTLE_BASE_INDEX]
    else:
        reference = landmarks[WRIST_INDEX]
    tip_distance = distance(finger.tip(landmarks), reference)
    middle_distance = distance(finger.middle(landmarks), reference)
    return tip_distance > middle_distance


def is_pen_down(chosen_finger: Finger, landmarks: list[Landmark]) -> bool:
    """Tell whether the hand is pointing with the chosen finger.

    The pen is down when the chosen finger is stretched out and the other fingers
    are folded. Opening the hand or closing the fist lifts the pen. The thumb is
    ignored when another finger is chosen, because it is often half open when
    pointing.
    """
    if not is_finger_extended(chosen_finger, landmarks):
        return False
    for finger in Finger:
        if finger is chosen_finger or finger is Finger.THUMB:
            continue
        if is_finger_extended(finger, landmarks):
            return False
    return True
