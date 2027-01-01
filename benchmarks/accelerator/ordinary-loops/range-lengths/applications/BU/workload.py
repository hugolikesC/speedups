"""Sum squared distances from the origin for a rectangular tile survey.

Each sampled tile contributes the square of its row address plus the
square of its column address, in squared grid units. Rows advance far
from zero while columns descend from near zero. The last row is sampled
in full even if that brings the number of tiles slightly above n.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    rows = isqrt(n)
    columns = (n + rows - 1) // rows if rows else 0
    row_base = 10**10 + rng.randint(-500, 500)
    column_base = rng.randint(-10, 10)
    row_step = rng.randint(1, 3)
    column_step = -rng.randint(1, 3)
    row_span = rows * row_step
    column_span = columns * (-column_step)
    return row_base, row_span, row_step, column_base, column_span, column_step


def total(row_base, row_span, row_step, column_base, column_span, column_step, /):
    distance = 0
    for row in range(row_base, row_base + row_span, row_step):
        for column in range(column_base, column_base - column_span, column_step):
            distance += row**2 + column**2
    return distance


def check(row_base, row_span, row_step, column_base, column_span, column_step, /):
    rows = row_span // row_step
    columns = column_span // (-column_step)
    # For k equally spaced values with step d, the mean square equals
    # the squared midpoint plus d**2 * (k**2 - 1) / 12. Double each
    # midpoint and scale by 12 to keep the calculation integral.
    row_mid2 = 2 * row_base + (rows - 1) * row_step
    column_mid2 = 2 * column_base + (columns - 1) * column_step
    row_mean12 = 3 * row_mid2**2 + row_step**2 * (rows**2 - 1)
    column_mean12 = 3 * column_mid2**2 + column_step**2 * (columns**2 - 1)
    return rows * columns * (row_mean12 + column_mean12) // 12
