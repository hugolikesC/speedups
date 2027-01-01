"""Score a reverse scan along a positioning rail.

The scanner takes readings every two or three encoder ticks, starting
at the high end of the selected span. Each reading costs a flat number
of points plus a rate in points per squared tick from the calibration
mark. Positions on either side of the mark contribute equally. An empty
span costs zero points.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    base = 10**10 + rng.randint(-9, 9)
    step = rng.choice((-2, -3))
    span = n * abs(step)
    flat = rng.randint(1, 12)
    rate = rng.randint(1, 5)
    return base, span, step, flat, rate


def total(base, span, step, flat, rate, /):
    points = 0
    for x in range(base, base - span, step):
        points += flat + rate * x**2
    return points


def check(base, span, step, flat, rate, /):
    # Expand (base + j * step) squared and sum j and j squared separately.
    n = (span + abs(step) - 1) // abs(step)
    linear = n * (n - 1) // 2
    square = n * (n - 1) * (2 * n - 1) // 6
    distance_sum = n * base**2 + 2 * base * step * linear + step**2 * square
    return n * flat + rate * distance_sum
