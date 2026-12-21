"""Main window of the application."""

import tkinter as tk
from tkinter import ttk

import cv2
import numpy as np
from PIL import Image, ImageTk

from handdraw.camera import FRAME_HEIGHT, FRAME_WIDTH, Camera, CameraError
from handdraw.drawing import Drawing, Point
from handdraw.drawing_overlay import draw_strokes
from handdraw.fingers import DEFAULT_FINGER, Finger
from handdraw.gestures import is_pen_down
from handdraw.hand_overlay import draw_hand
from handdraw.hand_tracker import HandTracker, Landmark
from handdraw.palette import DEFAULT_COLOR_NAME, PALETTE, to_hex
from handdraw.smoothing import PointSmoother

WINDOW_TITLE = "hand-draw"
VIDEO_WIDTH = FRAME_WIDTH
VIDEO_HEIGHT = FRAME_HEIGHT
REFRESH_DELAY_MS = 33  # about 30 frames per second
WAITING_MESSAGE = "Waiting for the camera..."
NO_CAMERA_TEXT = "No camera found"
TRACKING_ON_TEXT = "Hand tracking: on"
TRACKING_OFF_TEXT = "Hand tracking: off"
PEN_DOWN_TEXT = "Pen: down"
PEN_UP_TEXT = "Pen: up"
SWATCH_SIZE = 22  # width and height of a color button, in pixels


class MainWindow:
    """Top-level window with a toolbar on top and the video area below."""

    def __init__(
        self,
        camera: Camera | None = None,
        hand_tracker: HandTracker | None = None,
    ) -> None:
        self.camera = camera
        self.hand_tracker = hand_tracker
        self._camera_indexes: list[int] = []
        self.selected_finger = DEFAULT_FINGER
        self.pen_down = False
        self.drawing = Drawing()
        self.smoother = PointSmoother()
        self.selected_color_name = DEFAULT_COLOR_NAME

        self.root = tk.Tk()
        self.root.title(WINDOW_TITLE)
        self.root.resizable(False, False)
        self.root.protocol("WM_DELETE_WINDOW", self.close)

        self.toolbar = ttk.Frame(self.root, padding=5)
        self.toolbar.pack(side=tk.TOP, fill=tk.X)

        ttk.Label(self.toolbar, text="Camera:").pack(side=tk.LEFT)
        self.camera_selector = ttk.Combobox(self.toolbar, width=16, state="disabled")
        self.camera_selector.set(NO_CAMERA_TEXT)
        self.camera_selector.pack(side=tk.LEFT, padx=5)
        self.camera_selector.bind("<<ComboboxSelected>>", self._on_camera_selected)
        ttk.Label(self.toolbar, text="Finger:").pack(side=tk.LEFT, padx=(10, 0))
        self.finger_selector = ttk.Combobox(
            self.toolbar,
            width=10,
            state="readonly",
            values=[finger.label for finger in Finger],
        )
        self.finger_selector.current(list(Finger).index(self.selected_finger))
        self.finger_selector.pack(side=tk.LEFT, padx=5)
        self.finger_selector.bind("<<ComboboxSelected>>", self._on_finger_selected)
        tracking_text = TRACKING_ON_TEXT if hand_tracker is not None else TRACKING_OFF_TEXT
        self._tracking_label = ttk.Label(self.toolbar, text=tracking_text)
        self._tracking_label.pack(side=tk.RIGHT)
        self._pen_label = ttk.Label(self.toolbar, text=PEN_UP_TEXT)
        self._pen_label.pack(side=tk.RIGHT, padx=(0, 15))

        self.drawing_bar = ttk.Frame(self.root, padding=(5, 0, 5, 5))
        self.drawing_bar.pack(side=tk.TOP, fill=tk.X)
        self.undo_button = ttk.Button(self.drawing_bar, text="\u2190 Undo", command=self.undo)
        self.undo_button.pack(side=tk.LEFT)
        self.redo_button = ttk.Button(self.drawing_bar, text="Redo \u2192", command=self.redo)
        self.redo_button.pack(side=tk.LEFT, padx=(5, 0))
        self.clear_button = ttk.Button(self.drawing_bar, text="Clear", command=self.clear_drawing)
        self.clear_button.pack(side=tk.LEFT, padx=(5, 0))
        ttk.Label(self.drawing_bar, text="Color:").pack(side=tk.LEFT, padx=(15, 5))
        self.color_buttons: dict[str, tk.Button] = {}
        # With an image, the button size is given in pixels instead of characters.
        self._blank_image = tk.PhotoImage(master=self.root, width=1, height=1)
        for name, color in PALETTE.items():
            button = tk.Button(
                self.drawing_bar,
                image=self._blank_image,
                width=SWATCH_SIZE,
                height=SWATCH_SIZE,
                borderwidth=3,
                bg=to_hex(color),
                activebackground=to_hex(color),
                command=lambda name=name: self.select_color(name),
            )
            button.pack(side=tk.LEFT, padx=2)
            self.color_buttons[name] = button
        self.select_color(DEFAULT_COLOR_NAME)
        self.root.bind("<Control-z>", lambda event: self.undo())
        self.root.bind("<Control-y>", lambda event: self.redo())
        self._update_history_buttons()

        self.video_canvas = tk.Canvas(
            self.root,
            width=VIDEO_WIDTH,
            height=VIDEO_HEIGHT,
            bg="black",
            highlightthickness=0,
        )
        self.video_canvas.pack(side=tk.TOP)

        self.status_bar = ttk.Frame(self.root, padding=(5, 2))
        self.status_bar.pack(side=tk.TOP, fill=tk.X)
        self._status_label = ttk.Label(self.status_bar)
        self._status_label.pack(side=tk.LEFT)

        self._image_item = self.video_canvas.create_image(0, 0, anchor=tk.NW)
        self._text_item = self.video_canvas.create_text(
            VIDEO_WIDTH // 2,
            VIDEO_HEIGHT // 2,
            fill="white",
            font=("Arial", 16),
            justify=tk.CENTER,
            width=VIDEO_WIDTH - 40,
        )
        self._photo = None  # Tk forgets an image if Python does not keep a reference to it

        self.show_message(WAITING_MESSAGE)
        self._refresh_job = None

    @property
    def message(self) -> str:
        """Text currently displayed instead of the video (empty when a frame is shown)."""
        return self.video_canvas.itemcget(self._text_item, "text")

    @property
    def status(self) -> str:
        """Text currently displayed in the toolbar status area."""
        return str(self._status_label.cget("text"))

    @property
    def tracking_status(self) -> str:
        """Text telling whether hand tracking is on, displayed in the toolbar."""
        return str(self._tracking_label.cget("text"))

    @property
    def selected_color(self) -> tuple[int, int, int]:
        """BGR value of the color used for the new strokes."""
        return PALETTE[self.selected_color_name]

    @property
    def pen_status(self) -> str:
        """Text telling whether the pen is down or up, displayed in the toolbar."""
        return str(self._pen_label.cget("text"))

    @property
    def is_showing_frame(self) -> bool:
        return self._photo is not None

    def run(self) -> None:
        """Start the refresh loop and enter the Tk main loop."""
        self._refresh()
        self.root.mainloop()

    def close(self) -> None:
        """Stop the refresh loop and destroy the window."""
        if self._refresh_job is not None:
            self.root.after_cancel(self._refresh_job)
            self._refresh_job = None
        self.root.destroy()

    def set_status(self, text: str) -> None:
        """Display a short text in the toolbar, for example an error."""
        self._status_label.configure(text=text)

    def set_available_cameras(self, indexes: list[int]) -> None:
        """Fill the camera drop-down list with the given camera indexes."""
        self._camera_indexes = list(indexes)
        if not indexes:
            self.camera_selector["values"] = ()
            self.camera_selector.set(NO_CAMERA_TEXT)
            self.camera_selector.configure(state="disabled")
            return
        self.camera_selector["values"] = [f"Camera {index}" for index in indexes]
        self.camera_selector.configure(state="readonly")
        self._select_current_camera()

    def select_camera(self, index: int) -> None:
        """Switch to the camera with the given index.

        If it cannot be opened, the current camera is kept and an error is
        displayed in the toolbar.
        """
        if self.camera is None:
            return
        try:
            self.camera.switch(index)
        except CameraError as error:
            if self.camera.is_open:
                self.set_status(f"{error} Still using camera {self.camera.index}.")
            else:
                self.set_status(str(error))
        else:
            self.set_status("")
        self._select_current_camera()

    def select_finger(self, finger: Finger) -> None:
        """Choose the finger that will draw."""
        self.selected_finger = finger
        self.finger_selector.current(list(Finger).index(finger))

    def select_color(self, name: str) -> None:
        """Choose the color of the next strokes, given its name in the palette."""
        self.selected_color_name = name
        for button_name, button in self.color_buttons.items():
            if button_name == name:
                button.configure(relief=tk.SUNKEN)
            else:
                button.configure(relief=tk.RAISED)

    def undo(self) -> None:
        """Remove the newest stroke."""
        self.drawing.undo()
        self._update_history_buttons()

    def redo(self) -> None:
        """Put back the stroke removed by the last undo."""
        self.drawing.redo()
        self._update_history_buttons()

    def clear_drawing(self) -> None:
        """Erase everything that was drawn."""
        self.drawing.clear()
        self._update_history_buttons()

    def show_message(self, text: str) -> None:
        """Hide the video and display a text message instead."""
        self._photo = None
        self.video_canvas.itemconfigure(self._image_item, image="")
        self.video_canvas.itemconfigure(self._text_item, text=text)

    def show_frame(self, frame: np.ndarray) -> None:
        """Display a BGR frame, as returned by the camera, in the video area."""
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image = Image.fromarray(rgb_frame)
        if image.size != (VIDEO_WIDTH, VIDEO_HEIGHT):
            image = image.resize((VIDEO_WIDTH, VIDEO_HEIGHT))
        self._photo = ImageTk.PhotoImage(image, master=self.root)
        self.video_canvas.itemconfigure(self._image_item, image=self._photo)
        self.video_canvas.itemconfigure(self._text_item, text="")

    def update_frame(self) -> None:
        """Read one frame from the camera and display it."""
        if self.camera is None or not self.camera.is_open:
            return
        try:
            frame = self.camera.read()
        except CameraError as error:
            self._set_pen_down(False)
            self.drawing.end_stroke()
            self.smoother.reset()
            self.show_message(str(error))
        else:
            landmarks = self._track_hand(frame)
            draw_strokes(frame, self.drawing.strokes)
            if landmarks is not None:
                draw_hand(frame, landmarks, self.selected_finger.tip_index, filled=self.pen_down)
            self.show_frame(frame)
        self._update_history_buttons()

    def _track_hand(self, frame: np.ndarray) -> list[Landmark] | None:
        """Find the hand in the frame, then update the pen state and the drawing.

        While the pen is down, the smoothed tip of the chosen finger adds points to
        the current stroke. Lifting the pen, or losing the hand, ends the stroke.
        """
        landmarks = None
        if self.hand_tracker is not None:
            landmarks = self.hand_tracker.detect(frame)
        self._set_pen_down(landmarks is not None and is_pen_down(self.selected_finger, landmarks))
        if landmarks is not None and self.pen_down:
            tip = self.selected_finger.tip(landmarks)
            self._add_to_drawing(self.smoother.smooth(Point(tip.x, tip.y)))
        else:
            self.drawing.end_stroke()
            self.smoother.reset()
        return landmarks

    def _add_to_drawing(self, point: Point) -> None:
        """Continue the current stroke, or start a new one if the pen was just put down."""
        if self.drawing.is_drawing:
            self.drawing.add_point(point)
        else:
            self.drawing.start_stroke(point, self.selected_color)

    def _update_history_buttons(self) -> None:
        """Grey out the undo and redo buttons when they have nothing to do."""
        self.undo_button.state(["!disabled"] if self.drawing.can_undo else ["disabled"])
        self.redo_button.state(["!disabled"] if self.drawing.can_redo else ["disabled"])

    def _set_pen_down(self, pen_down: bool) -> None:
        """Remember whether the pen is down and show it in the toolbar."""
        self.pen_down = pen_down
        self._pen_label.configure(text=PEN_DOWN_TEXT if pen_down else PEN_UP_TEXT)

    def _select_current_camera(self) -> None:
        """Make the drop-down list show the camera that is really in use."""
        if self.camera is not None and self.camera.index in self._camera_indexes:
            self.camera_selector.current(self._camera_indexes.index(self.camera.index))
        else:
            self.camera_selector.set("")

    def _on_camera_selected(self, _event: tk.Event) -> None:
        position = self.camera_selector.current()
        if position >= 0:
            self.select_camera(self._camera_indexes[position])

    def _on_finger_selected(self, _event: tk.Event) -> None:
        self.select_finger(list(Finger)[self.finger_selector.current()])

    def _refresh(self) -> None:
        """Called every REFRESH_DELAY_MS to show the latest camera frame."""
        self.update_frame()
        self._refresh_job = self.root.after(REFRESH_DELAY_MS, self._refresh)
