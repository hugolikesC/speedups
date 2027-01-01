"""Measure the third spatial moment of a uniform train of calibration pulses.

Starting near a reference mark, a probe moves one millimetre backwards
between pulses. Each pulse has the same amplitude in microvolts. Weighting
it by the signed cube of its position relative to the mark gives a total
in microvolts times cubic millimetres. Opposite positions cancel.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    base = rng.randint(1, 10)
    pulse = rng.randint(1, 5)
    return base, n, pulse


def total(base, span, pulse, /):
    return sum(pulse * x ** 3 for x in range(base, base - span, -1))


def check(base, span, pulse, /):
    # For T(x) = x(x + 1)/2, T(x)^2 - T(x - 1)^2 equals x cubed
    # even for negative x. Summing leaves only the two endpoint terms.
    stop = base - span
    upper = base * (base + 1) // 2
    lower = stop * (stop + 1) // 2
    return pulse * (upper ** 2 - lower ** 2)
