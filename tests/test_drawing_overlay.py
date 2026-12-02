import numpy as np

from handdraw.drawing import Point, Stroke
from handdraw.drawing_overlay import draw_strokes

RED = (0, 0, 255)
BLUE = (255, 0, 0)


def make_frame(width=100, height=100):
    return np.zeros((height, width, 3), dtype=np.uint8)


def test_nothing_is_drawn_without_strokes():
    frame = make_frame()

    draw_strokes(frame, [])

    assert not frame.any()


def test_a_stroke_is_drawn_as_a_line_between_its_points():
    frame = make_frame()
    stroke = Stroke(RED, 3, [Point(0.1, 0.5), Point(0.9, 0.5)])

    draw_strokes(frame, [stroke])

    assert frame[50, 50].tolist() == list(RED)  # middle of the line
    assert frame[10, 50].tolist() == [0, 0, 0]  # far from the line


def test_a_stroke_follows_all_its_points():
    frame = make_frame()
    stroke = Stroke(RED, 3, [Point(0.1, 0.1), Point(0.9, 0.1), Point(0.9, 0.9)])

    draw_strokes(frame, [stroke])

    assert frame[10, 50].tolist() == list(RED)  # on the first segment
    assert frame[50, 90].tolist() == list(RED)  # on the second segment
    assert frame[50, 10].tolist() == [0, 0, 0]


def test_the_thickness_sets_the_width_of_the_line():
    thin = make_frame()
    thick = make_frame()

    draw_strokes(thin, [Stroke(RED, 1, [Point(0.1, 0.5), Point(0.9, 0.5)])])
    draw_strokes(thick, [Stroke(RED, 11, [Point(0.1, 0.5), Point(0.9, 0.5)])])

    assert thin[45, 50].tolist() == [0, 0, 0]
    assert thick[45, 50].tolist() == list(RED)


def test_a_single_point_is_drawn_as_a_dot():
    frame = make_frame()

    draw_strokes(frame, [Stroke(RED, 9, [Point(0.5, 0.5)])])

    assert frame[50, 50].tolist() == list(RED)
    assert frame[50, 53].tolist() == list(RED)
    assert frame[50, 70].tolist() == [0, 0, 0]


def test_points_are_scaled_to_the_frame_size():
    frame = make_frame(width=200, height=50)

    draw_strokes(frame, [Stroke(RED, 3, [Point(0.5, 0.5)])])

    assert frame[25, 100].tolist() == list(RED)


def test_each_stroke_keeps_its_own_color():
    frame = make_frame()
    red_line = Stroke(RED, 3, [Point(0.1, 0.2), Point(0.9, 0.2)])
    blue_line = Stroke(BLUE, 3, [Point(0.1, 0.8), Point(0.9, 0.8)])

    draw_strokes(frame, [red_line, blue_line])

    assert frame[20, 50].tolist() == list(RED)
    assert frame[80, 50].tolist() == list(BLUE)


def test_the_newest_stroke_is_drawn_on_top():
    frame = make_frame()
    old = Stroke(RED, 7, [Point(0.1, 0.5), Point(0.9, 0.5)])
    new = Stroke(BLUE, 7, [Point(0.5, 0.1), Point(0.5, 0.9)])

    draw_strokes(frame, [old, new])

    assert frame[50, 50].tolist() == list(BLUE)
