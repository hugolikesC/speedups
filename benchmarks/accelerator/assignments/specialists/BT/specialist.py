"""Advance the nested image proof counters using exact area differences."""


def advance(state, ticks):
    width, height, pixels, retained = state
    slope = 24 * width + 16 * height
    added_pixels = ticks * (slope + 384 * ticks)
    # Each copy charges its updated pixel count. The sum starts at one.
    added_bytes = ticks * (4 * pixels + (ticks + 1) * (2 * slope + 512 * ticks + 256))
    return width + 16 * ticks, height + 24 * ticks, pixels + added_pixels, retained + added_bytes
