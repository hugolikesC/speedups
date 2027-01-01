"""Total overlap area for a vector drawing program's stroke samples.

Each sample crosses a horizontal stroke with a vertical one at right angles.
The chart has one row per horizontal width and one column per vertical width.
Every width pair is drawn the same number of times at separate crossings.
The result counts square drawing units covered by both strokes. The chart
fills whole rows, so it can have slightly more than n samples.
"""

from math import isqrt
from random import Random


def generate(seed, n, distant):
    rng = Random(seed)
    rows = isqrt(n)
    columns = (n + rows - 1) // rows if rows else 0
    h_start = rng.randint(1, 4)
    v_start = rng.randint(1, 4)
    h_step = rng.randint(1, 3)
    v_step = rng.randint(1, 3)
    copies = rng.randint(1, 5)
    if distant:
        h_start += 10**10
    h_stop = h_start + rows * h_step
    v_stop = v_start + columns * v_step
    return h_start, h_stop, h_step, v_start, v_stop, v_step, copies


def total(h_start, h_stop, h_step, v_start, v_stop, v_step, copies):
    area = 0
    for horizontal in range(h_start, h_stop, h_step):
        for vertical in range(v_start, v_stop, v_step):
            area += horizontal * vertical * copies
    return area


def check(h_start, h_stop, h_step, v_start, v_stop, v_step, copies):
    # Every horizontal width meets every vertical width. Sum the two
    # arithmetic progressions separately, then multiply their totals.
    rows = (h_stop - h_start) // h_step
    columns = (v_stop - v_start) // v_step
    horizontal_sum = rows * (h_start + h_stop - h_step) // 2
    vertical_sum = columns * (v_start + v_stop - v_step) // 2
    return horizontal_sum * vertical_sum * copies
