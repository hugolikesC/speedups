"""Snow clearance invoice in cents for a route split into one-metre sections.

A wider stretch needs extra plough passes. A stretch with raised kerbs
costs more per pass per metre. The two stretches can overlap.
"""

import random
from math import isqrt


def generate(seed, n):
    rng = random.Random(seed)
    a, b, c, d = rng.sample(range(1, n - 1), 4)
    passes = rng.randint(1, 3)
    wide_passes = passes + rng.randint(1, 2)
    cents = rng.randint(2, 7)
    kerb_cents = cents + rng.randint(1, 4)

    # (x-a)(x-b) is nonpositive between the two markers, including both.
    width = ("if", "<=", 1, -(a + b), a * b, wide_passes, passes)
    price = ("if", "<=", 1, -(c + d), c * d, kerb_cents, cents)
    return n, ("*", width, price)


def _markers(stretch):
    # Both markers are integer roots of the monic quadratic.
    _, _, _, linear, constant, _, _ = stretch
    span = isqrt(linear * linear - 4 * constant)
    return (-linear - span) // 2, (-linear + span) // 2


def direct(n, expr):
    _, width, price = expr
    wide_start, wide_end = _markers(width)
    kerb_start, kerb_end = _markers(price)
    wide_passes, passes = width[5:]
    kerb_cents, cents = price[5:]
    total = 0
    for metre in range(n):
        count = wide_passes if wide_start <= metre <= wide_end else passes
        rate = kerb_cents if kerb_start <= metre <= kerb_end else cents
        total += count * rate
    return total
