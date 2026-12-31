"""Total studio rent in dollars over a sequence of rehearsals.

A grant lowers the hourly rent for a block of bookings. Longer full-cast
rehearsals begin during the grant and continue after it expires.
"""

from math import isqrt
from random import Random


def _block(first, last, inside, outside):
    # Both end sessions qualify because (x - first)(x - last) is nonpositive.
    return ("if", "<=", 1, -first - last, first * last, inside, outside)


def generate(seed, n):
    rng = Random(seed)
    grant_start = rng.randint(1, n // 4)
    cast_start = rng.randint(n // 4 + 1, n // 2)
    grant_end = rng.randint(n // 2, 3 * n // 4 - 1)
    cast_end = rng.randint(3 * n // 4, n - 2)
    hours = _block(cast_start, cast_end, rng.randint(4, 6), rng.randint(2, 3))
    rent = _block(grant_start, grant_end, rng.randint(12, 20), rng.randint(30, 55))
    return n, ("*", hours, rent)


def _booking_terms(block):
    # The two roots recover the original inclusive booking dates.
    _, _, _, b, c, inside, outside = block
    span = isqrt(b * b - 4 * c)
    return (-b - span) // 2, (-b + span) // 2, inside, outside


def direct(n, expr):
    start, finish, long_hours, short_hours = _booking_terms(expr[1])
    first, last, discounted, standard = _booking_terms(expr[2])
    dollars = 0
    for session in range(n):
        hours = long_hours if start <= session <= finish else short_hours
        hourly_rent = discounted if first <= session <= last else standard
        dollars += hours * hourly_rent
    return dollars
