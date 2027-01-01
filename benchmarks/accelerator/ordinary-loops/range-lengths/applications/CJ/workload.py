"""Compute a mixed moment of a rectangular sample from a synthetic line scanner.

Row addresses count scan lines from the start of a long recording. Column
addresses measure signed pixel offsets from the optical axis. Reading both
axes backwards, sum the row address times the squared column address over
all sampled cells. The result is in scan lines times squared pixels.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    rows = isqrt(n)
    columns = (n + rows - 1) // rows if rows else 0
    first_row = 10**10 + rng.randint(-9, 9)
    first_col = rng.randint(1, 10)
    row_gap = rng.randint(1, 3)
    col_gap = rng.randint(1, 3)
    return (
        first_row, rows * row_gap, -row_gap,
        first_col, columns * col_gap, -col_gap,
    )


def total(first_row, row_span, row_step, first_col, col_span, col_step, /):
    moment = 0
    for row in range(first_row, first_row - row_span, row_step):
        for col in range(first_col, first_col - col_span, col_step):
            moment += row * col**2
    return moment


def check(first_row, row_span, row_step, first_col, col_span, col_step, /):
    """Factor the rectangle into a sum of rows and a sum of squared columns."""
    rows = -(row_span // row_step)
    cols = -(col_span // col_step)
    row_sum = rows * (2 * first_row + (rows - 1) * row_step) // 2

    # Expand (first_col + j * col_step)**2 for j from zero through cols - 1.
    pairs = cols * (cols - 1)
    col_squares = (
        cols * first_col**2
        + pairs * first_col * col_step
        + pairs * (2 * cols - 1) * col_step**2 // 6
    )
    return row_sum * col_squares
