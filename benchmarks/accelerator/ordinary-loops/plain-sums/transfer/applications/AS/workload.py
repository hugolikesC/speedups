"""Find the largest drop in water level, in millimetres.

Readings arrive in time order and may be negative relative to the gauge
zero. The two readings need not be adjacent. Return zero for an empty
stream, a single reading or a level that never falls.
"""

from itertools import combinations
from random import Random


def generate(seed, n):
    rng = Random(seed)
    level = rng.randint(-250, 250)
    readings = []
    for _ in range(n):
        level += rng.randint(-4, 4)
        readings.append(level)
    return (readings,)


def total(readings):
    """For each endpoint the highest earlier reading gives the largest drop.

    One pass suffices, with constant extra space.
    """
    stream = iter(readings)
    peak = next(stream, None)
    if peak is None:
        return 0

    largest = 0
    for level in stream:
        if level >= peak:
            peak = level
        else:
            drop = peak - level
            if drop > largest:
                largest = drop
    return largest


def check(readings):
    """Compare every pair of positions in chronological order on short logs."""
    largest = 0
    for earlier, later in combinations(readings, 2):
        largest = max(largest, earlier - later)
    return largest
