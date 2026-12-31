"""Total rail fares in cents for a tour agency booking successive trains.

The agency reserves extra seats during a convention. A separate promotion
reduces the price per seat for a run of departures on the same route.
"""

import random
from math import isqrt


def generate(seed, n):
    rng = random.Random(seed)
    first, last = sorted(rng.sample(range(1, n - 1), 2))
    start, end = sorted(rng.sample(range(1, n - 1), 2))
    usual = rng.randint(2, 8)
    extra = rng.randint(4, 20)
    fare = 25 * rng.randint(24, 72)
    discount = 25 * rng.randint(4, 12)

    # The product of the signed offsets from the endpoints is nonpositive
    # exactly on the inclusive window between them.
    seats = ("if", "<=", 1, -(first + last), first * last, usual + extra, usual)
    price = ("if", "<=", 1, -(start + end), start * end, fare - discount, fare)
    return n, ("*", seats, price)


def _window(rate):
    # Recover the two departure numbers from their sum and product.
    _, _, _, b, c, inside, outside = rate
    span = isqrt(b * b - 4 * c)
    first = (-b - span) // 2
    return first, first + span, inside, outside


def direct(n, expr):
    first, last, expanded, usual = _window(expr[1])
    start, end, reduced, fare = _window(expr[2])
    total = 0
    for train in range(n):
        seats = expanded if first <= train <= last else usual
        cents = reduced if start <= train <= end else fare
        total += seats * cents
    return total
