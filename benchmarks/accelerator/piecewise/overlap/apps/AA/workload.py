"""Warehouse pallet space rental in cents over n whole hours.

An inbound load temporarily needs extra spaces. A negotiated hourly
discount starts while it is on site and continues after dispatch.
"""

from math import isqrt
import random


def generate(seed, n):
    rng = random.Random(seed)
    arrival, discount, dispatch, expiry = sorted(rng.sample(range(1, n), 4))
    regular = rng.randint(30, 240)
    loaded = regular + rng.randint(12, 96)
    standard = rng.randint(2, 6)
    reduced = rng.randint(1, standard - 1)

    def window(start, stop, inside, outside):
        # (x - start) * (x - last) includes both occupied endpoint hours.
        last = stop - 1
        return ("if", "<=", 1, -start - last, start * last, inside, outside)

    spaces = window(arrival, dispatch, loaded, regular)
    cents = window(discount, expiry, reduced, standard)
    return n, ("*", spaces, cents)


def direct(n, expr):
    def hours(window):
        # Recover the first included hour and the first excluded hour.
        _, _, _, b, c, inside, outside = window
        span = isqrt(b * b - 4 * c)
        return (-b - span) // 2, (-b + span) // 2 + 1, inside, outside

    arrival, dispatch, loaded, regular = hours(expr[1])
    discount, expiry, reduced, standard = hours(expr[2])
    bill = 0
    for hour in range(n):
        spaces = loaded if arrival <= hour < dispatch else regular
        cents = reduced if discount <= hour < expiry else standard
        bill += spaces * cents
    return bill
