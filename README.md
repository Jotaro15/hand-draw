# hand-draw

[![CI](https://github.com/Jotaro15/hand-draw/actions/workflows/ci.yml/badge.svg)](https://github.com/Jotaro15/hand-draw/actions/workflows/ci.yml)

Draw in the air with your hand and a webcam.

`hand-draw` tracks your hand through your camera, follows the finger you choose
and turns its movement into strokes on a small drawing app.

> **Status:** work in progress.

## Planned features

- Camera selection (built-in and external cameras)
- Hand tracking with 21 landmarks per hand
- Choice of the drawing finger
- Color palette, undo and redo
- Smoothing of the strokes
- Export of the drawing as a PNG image

## Usage

```bash
python -m handdraw
```

The application opens the first camera it finds and shows a live, mirrored view.
Use the drop-down list in the toolbar to switch to another camera.
If no camera can be opened, a message is displayed instead.

Cameras are detected when the application starts, so plug them in before launching it.

When a hand is visible, its 21 landmarks are drawn on the video. The first launch
downloads the MediaPipe hand landmark model (a few megabytes), so an internet
connection is needed once. The model is stored in `src/handdraw/models/` and is not
committed to the repository. If the download fails, the application still shows the
camera, and you can download the `hand_landmarker.task` file yourself (the link is
printed in the terminal) and save it in that folder.

The Finger drop-down in the toolbar chooses which finger will draw (the index finger
by default). Its tip is marked with a yellow circle on the video.

The pen is down when the chosen finger is stretched out and the other fingers are
folded, like when you point at something. The yellow circle is then filled and the
toolbar shows "Pen: down". Opening the hand or closing the fist lifts the pen. The
thumb is ignored when another finger is chosen.

While the pen is down, the tip of the chosen finger draws a blue line on the video.
Lifting the pen, or moving your hand out of the picture, ends the line, and pointing
again starts a new one. The Clear button erases the whole drawing.

The position of the fingertip is smoothed a little (each point is averaged with the
previous one), because hand tracking is slightly shaky. The line therefore follows the
finger with a small delay. The amount of smoothing is the `DEFAULT_SMOOTHING` constant
in `smoothing.py`.

The color buttons next to it choose the color of the next lines (blue by default).
Changing the color never affects the lines that are already drawn.

The Undo and Redo buttons (or Ctrl+Z and Ctrl+Y) remove the newest line and put it
back. A button is greyed out when it has nothing to do. Drawing a new line forgets the
lines that could have been redone, and Clear cannot be undone.

## Development setup

Requires Python 3.10 to 3.12.

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate      # Linux / macOS
pip install -e ".[dev]"
```

Run the tests and the linter:

```bash
pytest
ruff check .
```

## License

Released under the [MIT License](LICENSE).
