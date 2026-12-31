"""Daily rent in cents for a row of street market stalls.

The street widens near the square. A premium per metre applies along
the square, which overlaps the wide section and extends beyond it.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    # Keep both ends of the street outside both zones.
    wide_start, square_start, wide_end, square_end = sorted(
        rng.sample(range(1, n - 1), 4)
    )
    metres = rng.randint(2, 3)
    wide_metres = metres + rng.randint(1, 3)
    cents = 100 * rng.randint(7, 15)
    square_cents = cents + 100 * rng.randint(2, 6)

    # (x - start)(x - end) is nonpositive throughout the inclusive zone.
    frontage = ("if", "<=", 1, -wide_start - wide_end, wide_start * wide_end,
                wide_metres, metres)
    price = ("if", "<=", 1, -square_start - square_end, square_start * square_end,
             square_cents, cents)
    return n, ("*", frontage, price)


def _zone(rule):
    _, _, _, b, c, inside, outside = rule
    span = isqrt(b*b - 4*c)
    return (-b - span) // 2, (-b + span) // 2, inside, outside


def direct(n, expr):
    first, last, wide, normal = _zone(expr[1])
    start, end, premium, base = _zone(expr[2])
    total = 0
    for stall in range(n):
        metres = wide if first <= stall <= last else normal
        cents_per_metre = premium if start <= stall <= end else base
        total += metres * cents_per_metre
    return total
