"""Sum correction costs in wear points for a gantry calibration grid.

At each column the reference rail lies at the column coordinate plus a
mounting offset in row ticks. Correcting a test position costs the squared
row displacement times a positive price per squared tick. The price rises
with column reach. A distant sweep moves the row positions alone, leaving
the rail and column prices fixed. An empty grid costs zero points.
"""

from math import isqrt
from random import Random


def generate(seed, n, distant):
    rng = Random(seed)
    rows = isqrt(n)
    columns = (n + rows - 1) // rows if rows else 0
    row_start = rng.randint(0, 4)
    if distant:
        row_start += 10**10
    col_start = rng.randint(0, 4)
    row_step = rng.randint(1, 3)
    col_step = rng.randint(1, 3)
    row_stop = row_start + rows * row_step
    col_stop = col_start + columns * col_step
    offset = rng.randint(1, 5)
    base = rng.randint(1, 5)
    rise = rng.randint(1, 5)
    return (row_start, row_stop, row_step, col_start, col_stop, col_step,
            offset, base, rise)


def total(row_start, row_stop, row_step, col_start, col_stop, col_step,
          offset, base, rise):
    points = 0
    for row in range(row_start, row_stop, row_step):
        for column in range(col_start, col_stop, col_step):
            points += (row - column - offset)**2 * (base + rise * column)
    return points


def check(row_start, row_stop, row_step, col_start, col_stop, col_step,
          offset, base, rise):
    # Expand the squared error and share both row sums across all columns.
    rows = range(row_start, row_stop, row_step)
    first = sum(rows)
    second = sum(r * r for r in rows)
    price = base + rise * col_start
    points = 0
    for target in range(col_start + offset, col_stop + offset, col_step):
        squared_error = second - 2 * target * first + len(rows) * target**2
        points += price * squared_error
        price += rise * col_step
    return points
