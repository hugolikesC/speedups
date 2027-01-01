"""Sum outbound travel times to a rectangular sample of distant grid cells.

Each simulated trip starts at the origin and takes three ticks per row
and a fixed rate of ticks per column. Both coordinates increase across
the sample. The result counts travel ticks for one trip to each cell.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    rows = isqrt(n)
    columns = (n + rows - 1) // rows if rows else 0
    top = 10**10 + rng.randint(-500, 500)
    left = 10**10 + rng.randint(-500, 500)
    row_step = rng.randint(1, 3)
    col_step = rng.randint(1, 3)
    rate = rng.randint(1, 8)
    return top, rows * row_step, row_step, left, columns * col_step, col_step, rate


def total(top, row_span, row_step, left, col_span, col_step, rate, /):
    ticks = 0
    for row in range(top, top + row_span, row_step):
        for column in range(left, left + col_span, col_step):
            ticks += 3 * row + rate * column
    return ticks


def check(top, row_span, row_step, left, col_span, col_step, rate, /):
    # Pair each cell with its reflection through the rectangle's center.
    # The two times always sum to the cost of the two opposite corners.
    rows = row_span // row_step
    columns = col_span // col_step
    row_pair = 2 * top + row_span - row_step
    col_pair = 2 * left + col_span - col_step
    return rows * columns * (3 * row_pair + rate * col_pair) // 2
