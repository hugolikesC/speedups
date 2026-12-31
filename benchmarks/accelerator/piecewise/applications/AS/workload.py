"""Warranty reserve in cents for a sequence of production batches."""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    initial = rng.randint(50, 120)
    growth = rng.randint(8, 24)
    ramp = rng.randint(4, 12)
    volume = (
        "if", "<", 0, 1, -ramp,
        ("+", initial, ("*", growth, "x")),
        initial + growth * ramp,
    )

    normal = rng.randint(275, 520)
    surcharge = rng.randint(80, 200)
    allowance = rng.randint(25, 65)
    first = n * rng.randint(16, 32) // 100
    last = n * rng.randint(62, 83) // 100
    # Cover the final half of the affected lot, rounded down in batches.
    covered = first + (last - first + 2) // 2
    credit = ("if", ">=", 0, 1, -covered, -allowance, 0)
    rate = (
        "if", "<=", 1, -(first + last), first * last,
        ("+", normal + surcharge, credit),
        normal,
    )
    return n, ("*", volume, rate)


def _budget(batches, expr):
    _, volume, rate = expr
    ramp = -volume[4]
    initial, growth, capacity = volume[5][1], volume[5][2][1], volume[6]
    _, _, _, b, c, affected, normal = rate
    # The generator encodes (x - first) * (x - last) <= 0.
    width = isqrt(b * b - 4 * c)
    first, last = (-b - width) // 2, (-b + width) // 2
    _, gross, credit = affected
    covered, reduced = -credit[4], gross + credit[5]

    total = 0
    for x in batches:
        units = initial + growth * x if x < ramp else capacity
        cents = normal
        if first <= x <= last:
            cents = reduced if x >= covered else gross
        total += units * cents
    return total


def direct(n, expr):
    return _budget(range(n), expr)
