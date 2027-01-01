"""Sum squared delays between two trains of calibration pulses.

A timing grid lists reference pulses backward from a tick near zero
and later pulses forward from a distant tick. Each row and column pair
contributes its squared delay. The total in squared ticks is the
numerator of the mean squared delay over all possible pairs.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    rows = isqrt(n)
    columns = (n + rows - 1) // rows if rows else 0
    first_row = rng.randint(0, 9)
    first_col = 10**10 + rng.randint(-9, 9)
    drop = rng.randint(1, 3)
    rise = rng.randint(1, 3)
    return first_row, rows * drop, -drop, first_col, columns * rise, rise


def total(first_row, row_span, row_step, first_col, col_span, col_step, /):
    return sum(
        (row - col)**2
        for row in range(first_row, first_row - row_span, row_step)
        for col in range(first_col, first_col + col_span, col_step)
    )


def check(first_row, row_span, row_step, first_col, col_span, col_step, /):
    rows = -row_span // row_step
    columns = col_span // col_step
    # All pairs occur, so the mean squared delay is the squared difference
    # of the means plus both variances. Each doubled mean is the sum of the
    # first and last ticks. The variance of k ticks at spacing s is
    # (k**2 - 1) * s**2 / 12. Scale by twelve until the final division.
    gap = 2 * (first_row - first_col) + (rows - 1) * row_step - (columns - 1) * col_step
    spread = (rows**2 - 1) * row_step**2 + (columns**2 - 1) * col_step**2
    return rows * columns * (3 * gap**2 + spread) // 12
