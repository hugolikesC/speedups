"""Count ordered placements of a red and a blue counter across board sizes.

A board has a chosen row count and a fixed set of columns plus a chosen
number of extra columns. Both counters must occupy the same column in
different rows. Swapping their colors gives a different placement. The
result counts each placement once per board size. The distant variant
uses synthetic boards with ten billion more rows.
"""

from math import isqrt
from random import Random


def generate(seed, n, distant):
    rng = Random(seed)
    first_rows = rng.randint(2, 4)
    first_extra = rng.randint(0, 4)
    fixed_columns = rng.randint(1, 5)
    if distant:
        first_rows += 10**10
    height = isqrt(n)
    width = (n + height - 1) // height if height else 0
    return first_rows, first_rows + height, first_extra, first_extra + width, fixed_columns


def total(first_rows, stop_rows, first_extra, stop_extra, fixed_columns):
    placements = 0
    for rows in range(first_rows, stop_rows):
        for extra in range(first_extra, stop_extra):
            placements += rows * (rows - 1) * (extra + fixed_columns)
    return placements


def check(first_rows, stop_rows, first_extra, stop_extra, fixed_columns):
    # The product r(r-1)(r-2) increases by 3r(r-1) when r advances to r+1.
    # Its endpoint difference gives the sum of ordered row pairs times three.
    upper = stop_rows * (stop_rows - 1) * (stop_rows - 2)
    lower = first_rows * (first_rows - 1) * (first_rows - 2)
    pairs = (upper - lower) // 3
    # Every row pair can use any column from any of the widths.
    columns = sum(fixed_columns + c for c in range(first_extra, stop_extra))
    return pairs * columns
