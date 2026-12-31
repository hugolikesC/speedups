"""Bounding rectangle for a panorama assembled from rings of translated frames."""

from random import Random


NAMES = ("left", "top", "right", "bottom", "col_x", "col_y", "row_x", "row_y")
SOURCE = """left, right = left - col_x + row_x, right + col_x - row_x
top, bottom = top - col_y - row_y, bottom + col_y + row_y"""


def generate(seed):
    """Start with one projected frame and two overlapping grid displacements."""
    rng = Random(seed)
    width = rng.choice((2400, 3000, 4200, 6000))
    height = 2 * width // 3
    left = -width // 2 + rng.randint(-200, 200)
    top = -height // 2 + rng.randint(-200, 200)
    col_x = rng.randint(3 * width // 5, 4 * width // 5)
    col_y = rng.randint(0, height // 24)
    row_x = -rng.randint(0, width // 24)
    row_y = rng.randint(3 * height // 5, 4 * height // 5)
    return (left, top, left + width, top + height, col_x, col_y, row_x, row_y)


def direct(state, ticks):
    left, top, right, bottom, col_x, col_y, row_x, row_y = state
    for _ in range(ticks):
        left, right = left - col_x + row_x, right + col_x - row_x
        top, bottom = top - col_y - row_y, bottom + col_y + row_y
    return left, top, right, bottom, col_x, col_y, row_x, row_y
