"""The colors offered in the toolbar."""

from handdraw.drawing import DEFAULT_COLOR

# Color names and their BGR values (the order used by OpenCV), in toolbar order.
PALETTE = {
    "Blue": DEFAULT_COLOR,
    "Red": (0, 0, 255),
    "Green": (0, 170, 0),
    "Orange": (0, 140, 255),
    "Black": (0, 0, 0),
    "White": (255, 255, 255),
}
DEFAULT_COLOR_NAME = "Blue"


def to_hex(color: tuple[int, int, int]) -> str:
    """Convert a BGR color to the "#rrggbb" text that Tkinter understands."""
    blue, green, red = color
    return f"#{red:02x}{green:02x}{blue:02x}"
