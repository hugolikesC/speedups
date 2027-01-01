"""Compute the first moment of a synthetic line scan about its row axis.

A test ramp produces one more signal count per absolute row. The gain
also rises by one per row, with a separate initial value. The reference
axis runs parallel to the row coordinate, a few pixels left of column
zero. Each sample contributes its amplified signal times that horizontal
distance. The moment is in count-pixels and is zero for an empty scan.
"""

from math import isqrt
from random import Random


def generate(seed, n, distant):
    rng = Random(seed)
    rows = isqrt(n)
    columns = (n + rows - 1) // rows if rows else 0
    row_start = rng.randint(0, 4) + (10**10 if distant else 0)
    col_start = rng.randint(0, 4)
    row_step = rng.randint(1, 3)
    col_step = rng.randint(1, 3)
    row_stop = row_start + rows * row_step
    col_stop = col_start + columns * col_step
    baseline = rng.randint(1, 5)
    gain = rng.randint(1, 5)
    margin = rng.randint(1, 5)
    return (row_start, row_stop, row_step, col_start, col_stop, col_step,
            baseline, gain, margin)


def total(row_start, row_stop, row_step, col_start, col_stop, col_step,
          baseline, gain, margin):
    moment = 0
    for row in range(row_start, row_stop, row_step):
        for col in range(col_start, col_stop, col_step):
            moment += (row + baseline) * (row + gain) * (col + margin)
    return moment


def check(row_start, row_stop, row_step, col_start, col_stop, col_step,
          baseline, gain, margin):
    # Each column sees the same ramp. Expand and sum it once, then
    # multiply by the sum of the distances of the sampled columns.
    rows = range(row_start, row_stop, row_step)
    cols = range(col_start, col_stop, col_step)
    signal = sum(r * r for r in rows)
    signal += (baseline + gain) * sum(rows) + baseline * gain * len(rows)
    return signal * (sum(cols) + margin * len(cols))
