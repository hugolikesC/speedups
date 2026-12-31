"""Rotate one window with the display in a desktop layout preview."""

from random import Random


NAMES = ("ox", "oy", "width", "height", "left", "top", "right", "bottom")
SOURCE = (
    "left, top, right, bottom = ox + height - (bottom - oy), oy + (left - ox), "
    "ox + height - (top - oy), oy + (right - ox)\n"
    "width, height = height, width"
)


def generate(seed):
    rng = Random(seed)
    width, height = rng.choice((
        (1366, 768), (1920, 1080), (1920, 1200), (2560, 1440),
        (2560, 1600), (3440, 1440), (3840, 2160),
    ))
    if rng.randrange(2):
        width, height = height, width
    ox, oy = rng.choice((
        (0, 0), (-width, 0), (1920, -180), (240, -height), (0, 1080),
    ))
    window_w = rng.randint(320, width)
    window_h = rng.randint(200, height)
    left = ox + rng.randint(0, width - window_w)
    top = oy + rng.randint(0, height - window_h)
    right, bottom = left + window_w, top + window_h
    return ox, oy, width, height, left, top, right, bottom


def direct(state, ticks):
    ox, oy, width, height, left, top, right, bottom = state
    for _ in range(ticks):
        left, top, right, bottom = ox + height - (bottom - oy), oy + (left - ox), ox + height - (top - oy), oy + (right - ox)
        width, height = height, width
    return ox, oy, width, height, left, top, right, bottom
