import pytest

from handdraw.drawing import Point
from handdraw.smoothing import PointSmoother


def as_tuple(point):
    return (point.x, point.y)


def test_the_first_position_is_not_changed():
    smoother = PointSmoother()

    assert smoother.smooth(Point(0.4, 0.6)) == Point(0.4, 0.6)


def test_a_position_is_averaged_with_the_previous_one():
    smoother = PointSmoother(smoothing=0.5)
    smoother.smooth(Point(0.2, 0.2))

    assert as_tuple(smoother.smooth(Point(0.6, 0.4))) == pytest.approx((0.4, 0.3))


def test_a_higher_smoothing_stays_closer_to_the_previous_position():
    steady = PointSmoother(smoothing=0.9)
    quick = PointSmoother(smoothing=0.1)
    steady.smooth(Point(0.0, 0.0))
    quick.smooth(Point(0.0, 0.0))

    assert steady.smooth(Point(1.0, 1.0)).x < quick.smooth(Point(1.0, 1.0)).x


def test_a_smoothing_of_zero_changes_nothing():
    smoother = PointSmoother(smoothing=0)
    smoother.smooth(Point(0.1, 0.1))

    assert smoother.smooth(Point(0.7, 0.9)) == Point(0.7, 0.9)


def test_a_motionless_finger_stays_where_it_is():
    smoother = PointSmoother()
    for _ in range(5):
        point = smoother.smooth(Point(0.3, 0.8))

    assert as_tuple(point) == pytest.approx((0.3, 0.8))


def test_a_jump_is_spread_over_several_positions():
    smoother = PointSmoother(smoothing=0.5)
    smoother.smooth(Point(0.0, 0.0))

    xs = [smoother.smooth(Point(1.0, 0.0)).x for _ in range(3)]

    assert xs == pytest.approx([0.5, 0.75, 0.875])


def test_reset_makes_the_next_position_unchanged():
    smoother = PointSmoother()
    smoother.smooth(Point(0.1, 0.1))

    smoother.reset()

    assert smoother.smooth(Point(0.9, 0.9)) == Point(0.9, 0.9)


@pytest.mark.parametrize("smoothing", [-0.1, 1, 2])
def test_a_smoothing_outside_the_range_is_refused(smoothing):
    with pytest.raises(ValueError):
        PointSmoother(smoothing)
