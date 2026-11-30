import math

import pytest

from handdraw.fingers import Finger
from handdraw.gestures import distance, is_finger_extended, is_pen_down
from handdraw.hand_tracker import LANDMARK_COUNT, Landmark

# x position of the base of each finger in the fake hand below.
FINGER_BASE_X = {
    Finger.INDEX: 0.40,
    Finger.MIDDLE: 0.47,
    Finger.RING: 0.54,
    Finger.LITTLE: 0.61,
}
# Index of the first landmark of each finger (the three others follow it).
FIRST_LANDMARK = {
    Finger.THUMB: 1,
    Finger.INDEX: 5,
    Finger.MIDDLE: 9,
    Finger.RING: 13,
    Finger.LITTLE: 17,
}


def make_hand(extended_fingers):
    """Return the 21 landmarks of a right hand held upright, palm facing the camera.

    The fingers listed in extended_fingers are stretched out, the others are folded.
    Coordinates are simple round numbers so that the tests are easy to follow.
    """
    landmarks = [Landmark(0.5, 0.9) for _ in range(LANDMARK_COUNT)]  # 0 is the wrist
    for finger, x in FINGER_BASE_X.items():
        first = FIRST_LANDMARK[finger]
        landmarks[first] = Landmark(x, 0.65)  # base
        landmarks[first + 1] = Landmark(x, 0.55)  # middle joint
        if finger in extended_fingers:
            landmarks[first + 2] = Landmark(x, 0.48)
            landmarks[first + 3] = Landmark(x, 0.42)  # tip, far from the wrist
        else:
            landmarks[first + 2] = Landmark(x, 0.58)
            landmarks[first + 3] = Landmark(x, 0.62)  # tip, back towards the palm
    landmarks[1] = Landmark(0.45, 0.82)
    landmarks[2] = Landmark(0.38, 0.75)
    landmarks[3] = Landmark(0.33, 0.70)  # middle joint of the thumb
    if Finger.THUMB in extended_fingers:
        landmarks[4] = Landmark(0.27, 0.65)  # tip, away from the hand
    else:
        landmarks[4] = Landmark(0.45, 0.68)  # tip, across the palm
    return landmarks


def rotate(landmarks, degrees):
    """Turn the whole hand around the centre of the image."""
    angle = math.radians(degrees)
    cos, sin = math.cos(angle), math.sin(angle)
    turned = []
    for landmark in landmarks:
        x, y = landmark.x - 0.5, landmark.y - 0.5
        turned.append(Landmark(0.5 + x * cos - y * sin, 0.5 + x * sin + y * cos))
    return turned


def test_distance_between_two_landmarks():
    assert distance(Landmark(0.0, 0.0), Landmark(0.3, 0.4)) == pytest.approx(0.5)


@pytest.mark.parametrize("finger", list(Finger))
def test_every_finger_of_an_open_hand_is_extended(finger):
    open_hand = make_hand(set(Finger))

    assert is_finger_extended(finger, open_hand)


@pytest.mark.parametrize("finger", list(Finger))
def test_no_finger_of_a_fist_is_extended(finger):
    fist = make_hand(set())

    assert not is_finger_extended(finger, fist)


def test_only_the_stretched_finger_is_extended():
    hand = make_hand({Finger.MIDDLE})

    extended = [finger for finger in Finger if is_finger_extended(finger, hand)]

    assert extended == [Finger.MIDDLE]


@pytest.mark.parametrize("degrees", [0, 45, 90, 180, 270])
def test_a_turned_hand_gives_the_same_result(degrees):
    hand = rotate(make_hand({Finger.INDEX, Finger.THUMB}), degrees)

    extended = [finger for finger in Finger if is_finger_extended(finger, hand)]

    assert extended == [Finger.THUMB, Finger.INDEX]


@pytest.mark.parametrize("finger", list(Finger))
def test_pen_is_down_when_only_the_chosen_finger_points(finger):
    hand = make_hand({finger})

    assert is_pen_down(finger, hand)


def test_pen_is_up_with_an_open_hand():
    assert not is_pen_down(Finger.INDEX, make_hand(set(Finger)))


def test_pen_is_up_with_a_fist():
    assert not is_pen_down(Finger.INDEX, make_hand(set()))


def test_pen_is_up_when_another_finger_points():
    hand = make_hand({Finger.MIDDLE})

    assert not is_pen_down(Finger.INDEX, hand)


def test_pen_is_up_when_another_finger_is_stretched_too():
    hand = make_hand({Finger.INDEX, Finger.MIDDLE})

    assert not is_pen_down(Finger.INDEX, hand)


def test_the_thumb_is_ignored_when_another_finger_is_chosen():
    hand = make_hand({Finger.INDEX, Finger.THUMB})

    assert is_pen_down(Finger.INDEX, hand)


def test_the_thumb_counts_when_it_is_the_chosen_finger():
    hand = make_hand({Finger.THUMB, Finger.INDEX})

    assert not is_pen_down(Finger.THUMB, hand)


@pytest.mark.parametrize("degrees", [30, 90, 180])
def test_pen_is_down_whichever_way_the_hand_is_turned(degrees):
    hand = rotate(make_hand({Finger.INDEX}), degrees)

    assert is_pen_down(Finger.INDEX, hand)
