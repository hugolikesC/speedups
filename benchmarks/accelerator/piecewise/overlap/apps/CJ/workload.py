"""Rental cost in cents for temporary two-metre fence panels over n days."""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    # A separate unloading yard needs extra fencing from opening to closing.
    opening = n * rng.randint(15, 30) // 100
    closing = n * rng.randint(65, 82) // 100
    base = rng.randint(24, 60)
    extra = rng.randint(8, 22)
    panels = ("if", "<=", 1, -(opening + closing), opening * closing,
              base + extra, base)

    # The lower daily rate applies to every panel from this day onward.
    change = n * rng.randint(40, 55) // 100
    daily = rng.randint(35, 70)
    discount = rng.randint(5, 12)
    rate = ("if", ">=", 0, 1, -change, daily - discount, daily)
    return n, ("*", panels, rate)


def direct(n, expr):
    _, panels, rate = expr
    _, _, _, b, c, expanded, base = panels
    _, _, _, _, offset, reduced, daily = rate
    # Recover the inclusive yard dates and price the rental one day at a time.
    gap = isqrt(b * b - 4 * c)
    opening = (-b - gap) // 2
    closing = opening + gap
    change = -offset
    cents = 0
    for day in range(n):
        count = expanded if opening <= day <= closing else base
        cents += count * (daily if day < change else reduced)
    return cents
