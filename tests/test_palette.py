from handdraw.drawing import DEFAULT_COLOR
from handdraw.palette import DEFAULT_COLOR_NAME, PALETTE, to_hex


def test_the_default_color_is_the_first_one_of_the_palette():
    assert list(PALETTE)[0] == DEFAULT_COLOR_NAME
    assert PALETTE[DEFAULT_COLOR_NAME] == DEFAULT_COLOR


def test_every_color_is_different():
    assert len(set(PALETTE.values())) == len(PALETTE)


def test_every_color_has_three_channels_between_0_and_255():
    for color in PALETTE.values():
        assert len(color) == 3
        assert all(0 <= channel <= 255 for channel in color)


def test_to_hex_swaps_blue_and_red_because_colors_are_stored_as_bgr():
    assert to_hex((255, 0, 0)) == "#0000ff"  # blue
    assert to_hex((0, 0, 255)) == "#ff0000"  # red


def test_to_hex_pads_small_values():
    assert to_hex((0, 0, 0)) == "#000000"
    assert to_hex((1, 2, 3)) == "#030201"
