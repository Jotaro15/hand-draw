from handdraw.drawing import DEFAULT_COLOR, DEFAULT_THICKNESS, Drawing, Point


def test_a_new_drawing_is_empty():
    drawing = Drawing()

    assert drawing.strokes == []
    assert not drawing.is_drawing


def test_start_stroke_creates_a_stroke_with_its_first_point():
    drawing = Drawing()

    drawing.start_stroke(Point(0.1, 0.2))

    assert drawing.is_drawing
    assert len(drawing.strokes) == 1
    assert drawing.strokes[0].points == [Point(0.1, 0.2)]


def test_a_stroke_uses_the_default_color_and_thickness():
    drawing = Drawing()

    drawing.start_stroke(Point(0.5, 0.5))

    assert drawing.strokes[0].color == DEFAULT_COLOR
    assert drawing.strokes[0].thickness == DEFAULT_THICKNESS


def test_a_stroke_keeps_the_color_and_thickness_it_was_started_with():
    drawing = Drawing()

    drawing.start_stroke(Point(0.5, 0.5), color=(0, 255, 0), thickness=12)

    assert drawing.strokes[0].color == (0, 255, 0)
    assert drawing.strokes[0].thickness == 12


def test_add_point_extends_the_current_stroke():
    drawing = Drawing()
    drawing.start_stroke(Point(0.1, 0.1))

    drawing.add_point(Point(0.2, 0.2))
    drawing.add_point(Point(0.3, 0.3))

    assert drawing.strokes[0].points == [Point(0.1, 0.1), Point(0.2, 0.2), Point(0.3, 0.3)]


def test_add_point_does_nothing_when_the_pen_is_up():
    drawing = Drawing()

    drawing.add_point(Point(0.2, 0.2))

    assert drawing.strokes == []


def test_end_stroke_lifts_the_pen_but_keeps_the_stroke():
    drawing = Drawing()
    drawing.start_stroke(Point(0.1, 0.1))
    drawing.add_point(Point(0.2, 0.2))

    drawing.end_stroke()

    assert not drawing.is_drawing
    assert len(drawing.strokes) == 1
    assert len(drawing.strokes[0].points) == 2


def test_points_added_after_the_end_of_a_stroke_are_ignored():
    drawing = Drawing()
    drawing.start_stroke(Point(0.1, 0.1))
    drawing.end_stroke()

    drawing.add_point(Point(0.9, 0.9))

    assert drawing.strokes[0].points == [Point(0.1, 0.1)]


def test_strokes_are_kept_from_the_oldest_to_the_newest():
    drawing = Drawing()
    drawing.start_stroke(Point(0.1, 0.1))
    drawing.end_stroke()
    drawing.start_stroke(Point(0.9, 0.9))
    drawing.add_point(Point(0.8, 0.8))
    drawing.end_stroke()

    first_points = [stroke.points[0] for stroke in drawing.strokes]

    assert first_points == [Point(0.1, 0.1), Point(0.9, 0.9)]


def test_starting_a_stroke_closes_the_previous_one():
    drawing = Drawing()
    drawing.start_stroke(Point(0.1, 0.1))

    drawing.start_stroke(Point(0.9, 0.9))
    drawing.add_point(Point(0.8, 0.8))

    assert len(drawing.strokes) == 2
    assert drawing.strokes[0].points == [Point(0.1, 0.1)]
    assert drawing.strokes[1].points == [Point(0.9, 0.9), Point(0.8, 0.8)]


def test_clear_erases_everything_and_lifts_the_pen():
    drawing = Drawing()
    drawing.start_stroke(Point(0.1, 0.1))
    drawing.end_stroke()
    drawing.start_stroke(Point(0.2, 0.2))

    drawing.clear()
    drawing.add_point(Point(0.3, 0.3))

    assert drawing.strokes == []
    assert not drawing.is_drawing


def draw_stroke(drawing, x):
    """Draw a short stroke whose points are all at the given x position."""
    drawing.start_stroke(Point(x, 0.5))
    drawing.add_point(Point(x, 0.6))
    drawing.end_stroke()


def test_nothing_can_be_undone_or_redone_in_a_new_drawing():
    drawing = Drawing()

    assert not drawing.can_undo
    assert not drawing.can_redo


def test_undo_removes_the_newest_stroke():
    drawing = Drawing()
    draw_stroke(drawing, 0.1)
    draw_stroke(drawing, 0.2)

    drawing.undo()

    assert [stroke.points[0].x for stroke in drawing.strokes] == [0.1]
    assert drawing.can_redo


def test_undo_does_nothing_on_an_empty_drawing():
    drawing = Drawing()

    drawing.undo()

    assert drawing.strokes == []
    assert not drawing.can_redo


def test_redo_puts_back_the_stroke_that_was_removed():
    drawing = Drawing()
    draw_stroke(drawing, 0.1)
    draw_stroke(drawing, 0.2)
    drawing.undo()

    drawing.redo()

    assert [stroke.points[0].x for stroke in drawing.strokes] == [0.1, 0.2]
    assert not drawing.can_redo


def test_redo_does_nothing_when_nothing_was_undone():
    drawing = Drawing()
    draw_stroke(drawing, 0.1)

    drawing.redo()

    assert len(drawing.strokes) == 1


def test_several_undos_are_redone_in_the_right_order():
    drawing = Drawing()
    for x in (0.1, 0.2, 0.3):
        draw_stroke(drawing, x)

    drawing.undo()
    drawing.undo()
    drawing.redo()

    assert [stroke.points[0].x for stroke in drawing.strokes] == [0.1, 0.2]


def test_undo_can_remove_every_stroke_one_by_one():
    drawing = Drawing()
    draw_stroke(drawing, 0.1)
    draw_stroke(drawing, 0.2)

    drawing.undo()
    drawing.undo()

    assert drawing.strokes == []
    assert not drawing.can_undo


def test_a_new_stroke_after_an_undo_clears_what_could_be_redone():
    drawing = Drawing()
    draw_stroke(drawing, 0.1)
    drawing.undo()

    draw_stroke(drawing, 0.9)
    drawing.redo()

    assert [stroke.points[0].x for stroke in drawing.strokes] == [0.9]
    assert not drawing.can_redo


def test_undo_removes_the_stroke_in_progress_and_lifts_the_pen():
    drawing = Drawing()
    drawing.start_stroke(Point(0.1, 0.1))

    drawing.undo()
    drawing.add_point(Point(0.2, 0.2))

    assert drawing.strokes == []
    assert not drawing.is_drawing


def test_clear_also_forgets_what_could_be_redone():
    drawing = Drawing()
    draw_stroke(drawing, 0.1)
    drawing.undo()

    drawing.clear()
    drawing.redo()

    assert drawing.strokes == []
    assert not drawing.can_redo
