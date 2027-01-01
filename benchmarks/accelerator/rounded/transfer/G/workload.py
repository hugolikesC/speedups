"""Check alignment of a scrolling ticker across two stacked displays.

Each controller advances the graphic by the same number of pixels per
refresh. At each upper refresh, sample the last completed lower refresh.
Sum squared horizontal misalignment in pixels squared, tracking travel
before wrapping so a whole ticker of drift remains visible.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    # Both clocks run near 60000/1001 Hz. Their common nominal rate
    # cancels in the ratio, leaving integer parts per million.
    upper = 1000000 + rng.randint(-35, 35)
    lower = upper + rng.choice((-1, 1)) * rng.randint(8, 45)
    # At refresh zero the lower clock is phase/upper of a cycle ahead.
    phase = rng.randint(0, 2000)
    travel = rng.randint(2, 14)
    offset = rng.randint(-12, 12)

    # The lower display is offset + travel * (y - x) pixels ahead.
    linear = 2 * travel * offset
    square = travel * travel
    c = (offset * offset, -linear, linear, square, -2 * square, square,
         0, 0, 0, 0)
    return n, lower, phase, upper, c


def direct(n, a, b, d, c):
    travel = isqrt(c[3])
    offset = c[2] // (2 * travel)
    total = 0
    for x in range(n):
        # A partially elapsed cycle still shows the previous image.
        lower_count = (a * x + b) // d
        upper_position = travel * x
        lower_position = travel * lower_count + offset
        gap = lower_position - upper_position
        total += gap * gap
    return total
