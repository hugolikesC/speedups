"""Forecast bus ticket receipts in cents across consecutive departures.

An event brings extra riders. A promotional fare starts during the event
and continues after ridership returns to normal. Each rider buys one ticket.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    a, b, c, d = sorted(rng.sample(range(1, n - 1), 4))
    usual = rng.randint(10, 24)
    busy = usual + rng.randint(8, 22)
    fare = 25 * rng.randint(8, 18)
    promo = fare - 25 * rng.randint(1, 4)

    # The event covers departures a through c, the discount b through d.
    riders = ("if", ">=", -1, a + c, -a * c, busy, usual)
    cents = ("if", "<=", 1, -b - d, b * d, promo, fare)
    return n, ("*", riders, cents)


def direct(n, expr):
    _, riders, cents = expr
    _, _, _, s, t, busy, usual = riders
    _, _, _, u, v, promo, fare = cents
    # Each discriminant is the square of the distance between endpoints.
    event_span = isqrt(s*s + 4*t)
    event_first, event_last = (s - event_span) // 2, (s + event_span) // 2
    sale_span = isqrt(u*u - 4*v)
    sale_first, sale_last = (-u - sale_span) // 2, (-u + sale_span) // 2

    receipts = 0
    for trip in range(n):
        sold = busy if event_first <= trip <= event_last else usual
        price = promo if sale_first <= trip <= sale_last else fare
        receipts += sold * price
    return receipts
