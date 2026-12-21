import tkinter as tk

import numpy as np
import pytest

from handdraw.camera import CameraError
from handdraw.drawing import DEFAULT_COLOR, Point
from handdraw.fingers import Finger
from handdraw.hand_overlay import HIGHLIGHT_COLOR, HIGHLIGHT_RADIUS
from handdraw.hand_tracker import LANDMARK_COUNT, Landmark
from handdraw.palette import PALETTE, to_hex
from handdraw.ui.main_window import (
    NO_CAMERA_TEXT,
    PEN_DOWN_TEXT,
    PEN_UP_TEXT,
    TRACKING_OFF_TEXT,
    TRACKING_ON_TEXT,
    VIDEO_HEIGHT,
    VIDEO_WIDTH,
    WAITING_MESSAGE,
    WINDOW_TITLE,
    MainWindow,
)


class FakeCamera:
    """Minimal stand-in for handdraw.camera.Camera."""

    def __init__(self, frame=None, error=None, is_open=True, index=0, switch_error=None):
        self.frame = frame
        self.error = error
        self.is_open = is_open
        self.index = index
        self.switch_error = switch_error

    def read(self):
        if self.error is not None:
            raise self.error
        return self.frame

    def switch(self, index):
        if self.switch_error is not None:
            raise self.switch_error
        self.index = index


class FakeTracker:
    """Minimal stand-in for handdraw.hand_tracker.HandTracker."""

    def __init__(self, landmarks=None):
        self.landmarks = landmarks
        self.frames = []

    def detect(self, frame):
        self.frames.append(frame)
        return self.landmarks


def make_frame(width=VIDEO_WIDTH, height=VIDEO_HEIGHT):
    return np.zeros((height, width, 3), dtype=np.uint8)


@pytest.fixture
def make_window():
    windows = []

    def factory(camera=None, hand_tracker=None):
        try:
            window = MainWindow(camera, hand_tracker)
        except tk.TclError:
            pytest.skip("no display available")
        windows.append(window)
        return window

    yield factory
    for window in windows:
        window.close()


def test_window_title(make_window):
    assert make_window().root.title() == WINDOW_TITLE


def test_video_canvas_size(make_window):
    window = make_window()
    assert int(window.video_canvas["width"]) == VIDEO_WIDTH
    assert int(window.video_canvas["height"]) == VIDEO_HEIGHT


def test_window_starts_with_a_waiting_message(make_window):
    window = make_window()
    assert window.message == WAITING_MESSAGE
    assert not window.is_showing_frame


def test_show_frame_replaces_the_message(make_window):
    window = make_window()

    window.show_frame(make_frame())

    assert window.is_showing_frame
    assert window.message == ""


def test_show_message_replaces_the_frame(make_window):
    window = make_window()
    window.show_frame(make_frame())

    window.show_message("Something happened")

    assert not window.is_showing_frame
    assert window.message == "Something happened"


def test_show_frame_accepts_a_frame_of_another_size(make_window):
    window = make_window()

    window.show_frame(make_frame(width=1280, height=720))

    assert window.is_showing_frame


def test_update_frame_displays_the_camera_image(make_window):
    window = make_window(FakeCamera(frame=make_frame()))

    window.update_frame()

    assert window.is_showing_frame


def test_update_frame_displays_camera_errors(make_window):
    window = make_window(FakeCamera(error=CameraError("Cannot read from camera 0.")))

    window.update_frame()

    assert not window.is_showing_frame
    assert window.message == "Cannot read from camera 0."


def test_update_frame_ignores_a_camera_that_is_not_open(make_window):
    window = make_window(FakeCamera(frame=make_frame(), is_open=False))

    window.update_frame()

    assert window.message == WAITING_MESSAGE


def test_update_frame_does_nothing_without_a_camera(make_window):
    window = make_window()

    window.update_frame()

    assert window.message == WAITING_MESSAGE


def test_selector_is_disabled_when_no_camera_is_found(make_window):
    window = make_window()

    window.set_available_cameras([])

    assert str(window.camera_selector["state"]) == "disabled"
    assert window.camera_selector.get() == NO_CAMERA_TEXT


def test_selector_lists_the_available_cameras(make_window):
    window = make_window(FakeCamera(index=2))

    window.set_available_cameras([0, 2])

    assert list(window.camera_selector["values"]) == ["Camera 0", "Camera 2"]
    assert str(window.camera_selector["state"]) == "readonly"
    assert window.camera_selector.get() == "Camera 2"


def test_select_camera_switches_the_camera(make_window):
    camera = FakeCamera(index=0)
    window = make_window(camera)
    window.set_available_cameras([0, 1])

    window.select_camera(1)

    assert camera.index == 1
    assert window.camera_selector.get() == "Camera 1"
    assert window.status == ""


def test_select_camera_reports_a_failure_and_keeps_the_current_camera(make_window):
    camera = FakeCamera(index=0, switch_error=CameraError("Cannot open camera 1."))
    window = make_window(camera)
    window.set_available_cameras([0, 1])

    window.select_camera(1)

    assert camera.index == 0
    assert window.camera_selector.get() == "Camera 0"
    assert window.status == "Cannot open camera 1. Still using camera 0."


def test_select_camera_failure_without_an_open_camera_only_shows_the_error(make_window):
    camera = FakeCamera(
        index=0, is_open=False, switch_error=CameraError("Cannot open camera 1.")
    )
    window = make_window(camera)
    window.set_available_cameras([0, 1])

    window.select_camera(1)

    assert window.status == "Cannot open camera 1."


def test_a_successful_switch_clears_the_previous_error(make_window):
    camera = FakeCamera(index=0, switch_error=CameraError("Cannot open camera 1."))
    window = make_window(camera)
    window.set_available_cameras([0, 1])
    window.select_camera(1)

    camera.switch_error = None
    window.select_camera(1)

    assert camera.index == 1
    assert window.status == ""


def test_select_camera_does_nothing_without_a_camera(make_window):
    window = make_window()

    window.select_camera(1)

    assert window.status == ""


def test_choosing_an_item_in_the_list_switches_the_camera(make_window):
    camera = FakeCamera(index=0)
    window = make_window(camera)
    window.set_available_cameras([0, 1])

    window.camera_selector.current(1)
    window.camera_selector.event_generate("<<ComboboxSelected>>")
    window.root.update()

    assert camera.index == 1


def test_tracking_status_is_off_without_a_tracker(make_window):
    assert make_window().tracking_status == TRACKING_OFF_TEXT


def test_tracking_status_is_on_with_a_tracker(make_window):
    assert make_window(hand_tracker=FakeTracker()).tracking_status == TRACKING_ON_TEXT


def test_update_frame_draws_the_detected_hand(make_window):
    frame = make_frame()
    tracker = FakeTracker(landmarks=[Landmark(0.5, 0.5)] * LANDMARK_COUNT)
    window = make_window(FakeCamera(frame=frame), tracker)

    window.update_frame()

    assert window.is_showing_frame
    assert tracker.frames == [frame]
    assert frame.any()  # something was drawn on the black frame


def test_update_frame_draws_nothing_when_no_hand_is_found(make_window):
    frame = make_frame()
    window = make_window(FakeCamera(frame=frame), FakeTracker(landmarks=None))

    window.update_frame()

    assert window.is_showing_frame
    assert not frame.any()


def test_update_frame_draws_nothing_without_a_tracker(make_window):
    frame = make_frame()
    window = make_window(FakeCamera(frame=frame))

    window.update_frame()

    assert window.is_showing_frame
    assert not frame.any()


def test_the_index_finger_is_selected_by_default(make_window):
    window = make_window()

    assert window.selected_finger is Finger.INDEX
    assert window.finger_selector.get() == "Index"


def test_finger_selector_lists_the_five_fingers(make_window):
    window = make_window()

    labels = list(window.finger_selector["values"])

    assert labels == ["Thumb", "Index", "Middle", "Ring", "Little"]


def test_select_finger_updates_the_selector(make_window):
    window = make_window()

    window.select_finger(Finger.THUMB)

    assert window.selected_finger is Finger.THUMB
    assert window.finger_selector.get() == "Thumb"


def test_choosing_a_finger_in_the_list_selects_it(make_window):
    window = make_window()

    window.finger_selector.current(4)
    window.finger_selector.event_generate("<<ComboboxSelected>>")
    window.root.update()

    assert window.selected_finger is Finger.LITTLE


def test_update_frame_circles_the_tip_of_the_selected_finger(make_window):
    frame = make_frame()
    landmarks = [Landmark(0.1, 0.1)] * LANDMARK_COUNT
    landmarks[4] = Landmark(0.25, 0.5)  # tip of the thumb
    landmarks[12] = Landmark(0.75, 0.5)  # tip of the middle finger
    window = make_window(FakeCamera(frame=frame), FakeTracker(landmarks))
    window.select_finger(Finger.MIDDLE)

    window.update_frame()

    middle_circle = frame[240, 480 + HIGHLIGHT_RADIUS]  # x = 0.75 * 640, y = 0.5 * 480
    thumb_circle = frame[240, 160 + HIGHLIGHT_RADIUS]  # x = 0.25 * 640, y = 0.5 * 480
    assert middle_circle.tolist() == list(HIGHLIGHT_COLOR)
    assert thumb_circle.tolist() == [0, 0, 0]


def make_hand(*pointing_tips):
    """Return 21 landmarks with the wrist at the bottom and the given tips stretched out.

    Every other point is at the wrist, so only the fingers whose tip is listed
    (for example 8 for the index finger) are stretched.
    """
    landmarks = [Landmark(0.5, 0.9) for _ in range(LANDMARK_COUNT)]
    for tip in pointing_tips:
        landmarks[tip - 2] = Landmark(0.5, 0.6)  # middle joint of the finger
        landmarks[tip] = Landmark(0.5, 0.3)
    return landmarks


def test_pen_is_up_when_the_window_opens(make_window):
    window = make_window()

    assert not window.pen_down
    assert window.pen_status == PEN_UP_TEXT


def test_pen_goes_down_when_the_chosen_finger_points(make_window):
    window = make_window(FakeCamera(frame=make_frame()), FakeTracker(make_hand(8)))

    window.update_frame()

    assert window.pen_down
    assert window.pen_status == PEN_DOWN_TEXT


def test_pen_stays_up_when_the_hand_is_open(make_window):
    window = make_window(FakeCamera(frame=make_frame()), FakeTracker(make_hand(8, 12)))

    window.update_frame()

    assert not window.pen_down
    assert window.pen_status == PEN_UP_TEXT


def test_pen_follows_the_selected_finger(make_window):
    window = make_window(FakeCamera(frame=make_frame()), FakeTracker(make_hand(12)))
    window.update_frame()
    assert not window.pen_down  # the index finger is chosen, the middle finger points

    window.select_finger(Finger.MIDDLE)
    window.update_frame()

    assert window.pen_down


def test_pen_goes_up_when_the_hand_disappears(make_window):
    tracker = FakeTracker(make_hand(8))
    window = make_window(FakeCamera(frame=make_frame()), tracker)
    window.update_frame()
    assert window.pen_down

    tracker.landmarks = None
    window.update_frame()

    assert not window.pen_down
    assert window.pen_status == PEN_UP_TEXT


def test_pen_goes_up_when_the_camera_fails(make_window):
    camera = FakeCamera(frame=make_frame())
    window = make_window(camera, FakeTracker(make_hand(8)))
    window.update_frame()
    assert window.pen_down

    camera.error = CameraError("Lost the camera.")
    window.update_frame()

    assert not window.pen_down


def test_pen_stays_up_without_a_tracker(make_window):
    window = make_window(FakeCamera(frame=make_frame()))

    window.update_frame()

    assert not window.pen_down


def test_the_fingertip_circle_is_filled_when_the_pen_is_down(make_window):
    pointing_frame = make_frame()
    open_frame = make_frame()
    pointing_window = make_window(FakeCamera(frame=pointing_frame), FakeTracker(make_hand(8)))
    open_window = make_window(FakeCamera(frame=open_frame), FakeTracker(make_hand(8, 12)))

    pointing_window.update_frame()
    open_window.update_frame()

    inside_circle = (144, 320 + HIGHLIGHT_RADIUS - 3)  # tip at x = 0.5 * 640, y = 0.3 * 480
    assert pointing_frame[inside_circle].tolist() == list(HIGHLIGHT_COLOR)
    assert open_frame[inside_circle].tolist() == [0, 0, 0]


def make_pointing_hand(tip_x=0.5):
    """Return a hand pointing with the index finger, whose tip is at (tip_x, 0.3)."""
    landmarks = make_hand(8)
    landmarks[8] = Landmark(tip_x, 0.3)
    return landmarks


def test_the_drawing_is_empty_at_first(make_window):
    window = make_window()

    assert window.drawing.strokes == []


def test_pointing_starts_a_stroke_at_the_fingertip(make_window):
    window = make_window(FakeCamera(frame=make_frame()), FakeTracker(make_pointing_hand()))

    window.update_frame()

    assert len(window.drawing.strokes) == 1
    assert window.drawing.strokes[0].points == [Point(0.5, 0.3)]


def test_moving_the_fingertip_extends_the_stroke(make_window):
    camera = FakeCamera(frame=make_frame())
    tracker = FakeTracker(make_pointing_hand(0.5))
    window = make_window(camera, tracker)
    window.update_frame()

    tracker.landmarks = make_pointing_hand(0.6)
    window.update_frame()

    assert len(window.drawing.strokes) == 1
    first, second = window.drawing.strokes[0].points
    assert first == Point(0.5, 0.3)
    assert second.x == pytest.approx(0.55)  # smoothed: halfway between 0.5 and 0.6
    assert second.y == pytest.approx(0.3)


def test_nothing_is_drawn_while_the_pen_is_up(make_window):
    window = make_window(FakeCamera(frame=make_frame()), FakeTracker(make_hand(8, 12)))

    window.update_frame()

    assert window.drawing.strokes == []


def test_lifting_the_pen_ends_the_stroke(make_window):
    camera = FakeCamera(frame=make_frame())
    tracker = FakeTracker(make_pointing_hand(0.5))
    window = make_window(camera, tracker)
    window.update_frame()

    tracker.landmarks = make_hand(8, 12)  # open hand: the pen goes up
    window.update_frame()
    tracker.landmarks = make_pointing_hand(0.8)  # pointing again: new stroke
    window.update_frame()

    assert len(window.drawing.strokes) == 2
    assert window.drawing.strokes[0].points == [Point(0.5, 0.3)]
    assert window.drawing.strokes[1].points == [Point(0.8, 0.3)]


def test_losing_the_hand_ends_the_stroke(make_window):
    camera = FakeCamera(frame=make_frame())
    tracker = FakeTracker(make_pointing_hand(0.5))
    window = make_window(camera, tracker)
    window.update_frame()

    tracker.landmarks = None
    window.update_frame()
    tracker.landmarks = make_pointing_hand(0.8)
    window.update_frame()

    assert len(window.drawing.strokes) == 2


def test_a_camera_error_ends_the_stroke(make_window):
    camera = FakeCamera(frame=make_frame())
    window = make_window(camera, FakeTracker(make_pointing_hand()))
    window.update_frame()

    camera.error = CameraError("Lost the camera.")
    window.update_frame()

    assert not window.drawing.is_drawing
    assert len(window.drawing.strokes) == 1


def test_the_selected_finger_is_the_one_that_draws(make_window):
    window = make_window(FakeCamera(frame=make_frame()), FakeTracker(make_hand(12)))
    window.select_finger(Finger.MIDDLE)

    window.update_frame()

    assert window.drawing.strokes[0].points == [Point(0.5, 0.3)]


def test_strokes_stay_painted_on_the_video(make_window):
    camera = FakeCamera(frame=make_frame())
    tracker = FakeTracker(make_pointing_hand(0.5))
    window = make_window(camera, tracker)
    window.update_frame()
    tracker.landmarks = make_pointing_hand(0.6)
    window.update_frame()

    camera.frame = make_frame()  # a new frame, without any hand any more
    tracker.landmarks = None
    window.update_frame()

    assert camera.frame[144, 352].tolist() == list(DEFAULT_COLOR)  # between x = 320 and x = 384


def test_clear_drawing_erases_the_strokes(make_window):
    window = make_window(FakeCamera(frame=make_frame()), FakeTracker(make_pointing_hand()))
    window.update_frame()

    window.clear_drawing()

    assert window.drawing.strokes == []
    assert not window.drawing.is_drawing


def test_the_clear_button_erases_the_strokes(make_window):
    window = make_window(FakeCamera(frame=make_frame()), FakeTracker(make_pointing_hand()))
    window.update_frame()

    window.clear_button.invoke()

    assert window.drawing.strokes == []


def test_pointing_again_after_clearing_starts_a_new_stroke(make_window):
    window = make_window(FakeCamera(frame=make_frame()), FakeTracker(make_pointing_hand()))
    window.update_frame()

    window.clear_drawing()
    window.update_frame()

    assert len(window.drawing.strokes) == 1


def test_blue_is_the_selected_color_at_first(make_window):
    window = make_window()

    assert window.selected_color_name == "Blue"
    assert window.selected_color == PALETTE["Blue"]


def test_there_is_one_button_for_each_color_of_the_palette(make_window):
    window = make_window()

    assert list(window.color_buttons) == list(PALETTE)
    for name, color in PALETTE.items():
        assert window.color_buttons[name].cget("bg") == to_hex(color)


def test_clicking_a_color_button_selects_that_color(make_window):
    window = make_window()

    window.color_buttons["Red"].invoke()

    assert window.selected_color_name == "Red"
    assert window.selected_color == PALETTE["Red"]


def test_only_the_selected_color_button_looks_pressed(make_window):
    window = make_window()

    window.select_color("Green")

    reliefs = {name: str(button.cget("relief")) for name, button in window.color_buttons.items()}
    assert reliefs["Green"] == "sunken"
    assert all(relief == "raised" for name, relief in reliefs.items() if name != "Green")


def test_new_strokes_use_the_selected_color(make_window):
    window = make_window(FakeCamera(frame=make_frame()), FakeTracker(make_pointing_hand()))
    window.select_color("Orange")

    window.update_frame()

    assert window.drawing.strokes[0].color == PALETTE["Orange"]


def test_changing_the_color_does_not_change_the_stroke_in_progress(make_window):
    camera = FakeCamera(frame=make_frame())
    tracker = FakeTracker(make_pointing_hand(0.5))
    window = make_window(camera, tracker)
    window.update_frame()

    window.select_color("Red")
    tracker.landmarks = make_pointing_hand(0.6)
    window.update_frame()
    tracker.landmarks = make_hand(8, 12)  # open hand: the pen goes up
    window.update_frame()
    tracker.landmarks = make_pointing_hand(0.8)
    window.update_frame()

    colors = [stroke.color for stroke in window.drawing.strokes]
    assert colors == [PALETTE["Blue"], PALETTE["Red"]]


def test_the_color_is_kept_when_the_drawing_is_cleared(make_window):
    window = make_window()
    window.select_color("Black")

    window.clear_drawing()

    assert window.selected_color_name == "Black"


def test_two_windows_can_be_open_at_the_same_time(make_window):
    first = make_window()
    second = make_window()

    second.select_color("Red")

    assert first.selected_color_name == "Blue"
    assert second.selected_color_name == "Red"


def draw_one_stroke(window, tracker, x=0.5):
    """Draw one stroke with the fake hand: point, move, then open the hand."""
    tracker.landmarks = make_pointing_hand(x)
    window.update_frame()
    tracker.landmarks = make_pointing_hand(x + 0.1)
    window.update_frame()
    tracker.landmarks = make_hand(8, 12)  # open hand: the pen goes up
    window.update_frame()


def is_disabled(button):
    return button.instate(["disabled"])


def test_undo_and_redo_buttons_are_disabled_at_first(make_window):
    window = make_window()

    assert is_disabled(window.undo_button)
    assert is_disabled(window.redo_button)


def test_the_undo_button_is_enabled_once_something_is_drawn(make_window):
    tracker = FakeTracker(make_hand(8, 12))
    window = make_window(FakeCamera(frame=make_frame()), tracker)

    draw_one_stroke(window, tracker)

    assert not is_disabled(window.undo_button)
    assert is_disabled(window.redo_button)


def test_the_undo_button_removes_the_newest_stroke(make_window):
    tracker = FakeTracker(make_hand(8, 12))
    window = make_window(FakeCamera(frame=make_frame()), tracker)
    draw_one_stroke(window, tracker, 0.2)
    draw_one_stroke(window, tracker, 0.6)

    window.undo_button.invoke()

    assert len(window.drawing.strokes) == 1
    assert window.drawing.strokes[0].points[0] == Point(0.2, 0.3)
    assert not is_disabled(window.redo_button)


def test_the_redo_button_puts_the_stroke_back(make_window):
    tracker = FakeTracker(make_hand(8, 12))
    window = make_window(FakeCamera(frame=make_frame()), tracker)
    draw_one_stroke(window, tracker)
    window.undo_button.invoke()

    window.redo_button.invoke()

    assert len(window.drawing.strokes) == 1
    assert is_disabled(window.redo_button)
    assert not is_disabled(window.undo_button)


def test_the_buttons_are_disabled_again_after_undoing_everything(make_window):
    tracker = FakeTracker(make_hand(8, 12))
    window = make_window(FakeCamera(frame=make_frame()), tracker)
    draw_one_stroke(window, tracker)

    window.undo()

    assert is_disabled(window.undo_button)
    assert not is_disabled(window.redo_button)


def test_drawing_again_disables_the_redo_button(make_window):
    tracker = FakeTracker(make_hand(8, 12))
    window = make_window(FakeCamera(frame=make_frame()), tracker)
    draw_one_stroke(window, tracker, 0.2)
    window.undo()

    draw_one_stroke(window, tracker, 0.6)

    assert is_disabled(window.redo_button)


def test_an_undone_stroke_disappears_from_the_video(make_window):
    camera = FakeCamera(frame=make_frame())
    tracker = FakeTracker(make_hand(8, 12))
    window = make_window(camera, tracker)
    draw_one_stroke(window, tracker)  # a line from x = 320 to x = 384 at y = 144
    window.undo()

    camera.frame = make_frame()
    window.update_frame()

    assert camera.frame[144, 352].tolist() == [0, 0, 0]


def test_the_clear_button_disables_the_undo_button(make_window):
    tracker = FakeTracker(make_hand(8, 12))
    window = make_window(FakeCamera(frame=make_frame()), tracker)
    draw_one_stroke(window, tracker)

    window.clear_button.invoke()

    assert is_disabled(window.undo_button)
    assert is_disabled(window.redo_button)


def test_control_z_undoes_and_control_y_redoes(make_window):
    tracker = FakeTracker(make_hand(8, 12))
    window = make_window(FakeCamera(frame=make_frame()), tracker)
    draw_one_stroke(window, tracker)
    window.root.focus_force()  # key events go to the window that has the focus
    window.root.update()

    window.root.event_generate("<Control-z>")
    assert window.drawing.strokes == []

    window.root.event_generate("<Control-y>")
    assert len(window.drawing.strokes) == 1


def test_the_stroke_follows_the_fingertip_with_a_delay(make_window):
    camera = FakeCamera(frame=make_frame())
    tracker = FakeTracker(make_pointing_hand(0.2))
    window = make_window(camera, tracker)
    window.update_frame()

    tracker.landmarks = make_pointing_hand(0.8)
    for _ in range(3):
        window.update_frame()

    last_x = window.drawing.strokes[0].points[-1].x
    assert 0.2 < last_x < 0.8  # moving towards the fingertip without reaching it yet


def test_a_new_stroke_starts_exactly_at_the_fingertip(make_window):
    camera = FakeCamera(frame=make_frame())
    tracker = FakeTracker(make_pointing_hand(0.2))
    window = make_window(camera, tracker)
    window.update_frame()
    tracker.landmarks = make_hand(8, 12)  # open hand: the pen goes up
    window.update_frame()

    tracker.landmarks = make_pointing_hand(0.8)
    window.update_frame()

    assert window.drawing.strokes[1].points == [Point(0.8, 0.3)]


def test_a_new_stroke_after_a_camera_error_starts_exactly_at_the_fingertip(make_window):
    camera = FakeCamera(frame=make_frame())
    tracker = FakeTracker(make_pointing_hand(0.2))
    window = make_window(camera, tracker)
    window.update_frame()
    camera.error = CameraError("camera unplugged")
    window.update_frame()
    camera.error = None

    tracker.landmarks = make_pointing_hand(0.8)
    window.update_frame()

    assert window.drawing.strokes[1].points == [Point(0.8, 0.3)]
