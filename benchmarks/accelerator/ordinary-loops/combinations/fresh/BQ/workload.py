"""Count isolated thickness peaks along a roll of paper.

A gauge records thickness in whole micrometres at evenly spaced points.
A reading counts only if it exceeds both immediate neighbours. Endpoints
and flat peaks do not count, so fewer than three readings give zero.
"""

from itertools import pairwise
from random import Random


def generate(seed, n):
    rng = Random(seed)
    target = rng.randint(70, 150)
    offset = 0
    readings = []
    for _ in range(n):
        # Local thickness can shift for a stretch of the roll.
        if rng.randrange(20) == 0:
            offset = rng.randint(-4, 4)
        readings.append(target + offset + rng.randint(-1, 1))
    return (readings,)


def total(readings):
    peaks = 0
    for i in range(1, len(readings) - 1):
        if readings[i - 1] < readings[i] > readings[i + 1]:
            peaks += 1
    return peaks


def check(readings):
    """A rise followed immediately by a fall gives one peak."""
    changes = (b - a for a, b in pairwise(readings))
    return sum(before > 0 and after < 0 for before, after in pairwise(changes))
