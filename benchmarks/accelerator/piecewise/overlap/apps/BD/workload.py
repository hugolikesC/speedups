"""Cartage cost in cents for harvest crates at equally spaced orchard bays.

A central block stages extra crates. Bays close to the trailer qualify for
a lower fee per crate. Distance is measured in bay spacings.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    first = rng.randint(1, n // 3)
    last = rng.randint(n // 2, n - 2)
    usual = rng.randint(2, 5)
    busy = usual + rng.randint(2, 6)
    # Both endpoints of the busy block get the larger allocation.
    crates = ("if", "<=", 1, -first - last, first * last, busy, usual)

    margin = (n + 2) // 3
    trailer = rng.randint(margin, n - 1 - margin)
    limit = 1 + rng.randint(max(1, n // 10), n // 4)
    near = rng.randint(15, 40)
    far = near + rng.randint(10, 25)
    # At exactly the distance limit the regular fee applies.
    fee = ("if", "<", 1, -2 * trailer, trailer**2 - limit**2, near, far)
    return n, ("*", crates, fee)


def direct(n, expr):
    _, crates, fee = expr
    _, _, _, b, c, busy, usual = crates
    gap = isqrt(b * b - 4 * c)
    first, last = (-b - gap) // 2, (-b + gap) // 2
    _, _, _, slope, offset, near, far = fee
    trailer = -slope // 2
    limit = isqrt(trailer**2 - offset)

    cents = 0
    for bay in range(n):
        count = busy if first <= bay <= last else usual
        rate = near if abs(bay - trailer) < limit else far
        cents += count * rate
    return cents
