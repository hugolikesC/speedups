"""Score a simulated carriage scan along a rail.

The carriage starts near the centre mark and moves down one millimetre
between stops. Each stop costs a fixed rate in points plus a penalty for
distance from the centre. The weight is in points per square millimetre.
The total includes the starting stop when the scan is nonempty.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    base = rng.randint(0, 7)
    weight = rng.randint(1, 5)
    rate = rng.randint(1, 9)
    return base, n, weight, rate


def total(base, span, weight, rate, /):
    score = 0
    for x in range(base, base - span, -1):
        score += weight * x**2 + rate
    return score


def check(base, span, weight, rate, /):
    # F(x) = x(x+1)(2x+1)/6 satisfies F(x) - F(x-1) = x squared for
    # every signed integer. The difference also covers scans across zero.
    stop = base - span
    upper = base * (base + 1) * (2 * base + 1)
    lower = stop * (stop + 1) * (2 * stop + 1)
    return weight * ((upper - lower) // 6) + rate * span
