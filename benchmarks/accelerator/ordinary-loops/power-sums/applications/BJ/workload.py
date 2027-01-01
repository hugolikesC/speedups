"""Measure the signed seventh spatial moment of a uniform calibration strip.

A scanner reads alternate rows in opposite directions. On a descending
pass it samples once per encoder tick. Each sample has the same intensity
in digital counts. The moment about the reference mark is measured in
counts times ticks to the seventh power. Opposite displacements cancel
and an empty pass contributes zero.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    origin = rng.randint(-4, 4)
    first = origin + rng.randint(-2, 8)
    intensity = rng.randint(1, 24)
    return first, first - n, origin, intensity


def total(first, stop, origin, intensity):
    moment = 0
    for tick in range(first, stop, -1):
        displacement = tick - origin
        moment += intensity * displacement * (displacement ** 3) ** 2
    return moment


def _prefix(x):
    # Subtracting the value at x - 1 gives x**7, even for negative x.
    t = x * (x + 1)
    return t * t * (3 * t * t - 4 * t + 2) // 24


def check(first, stop, origin, intensity):
    return intensity * (_prefix(first - origin) - _prefix(stop - origin))
