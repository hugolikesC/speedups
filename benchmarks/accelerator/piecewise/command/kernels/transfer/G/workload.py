"""Daily cold storage rent in cents, with one late maintenance day waived."""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    # The opening lot ships one pallet each evening until only base stock remains.
    base = rng.randint(12, 48)
    opening = base + rng.randint(2, 6)
    regular = ("if", "<", 0, 1, base - opening, ("-", opening, "x"), base)

    # A second lot arrives before a power surcharge and leaves during it.
    arrival = rng.randint(1, n // 4)
    surcharge = rng.randint(n // 4 + 1, n // 2 - 1)
    departure = rng.randint(n // 2, 5 * n // 8)
    waived = rng.randint(3 * n // 4, n - 2)
    expiry = rng.randint(waived + 1, n - 1)
    extra = rng.randint(6, 36)
    cents = rng.randint(55, 130)
    peak = cents + rng.randint(8, 30)

    # Each pair of roots marks the first and last included day.
    last = departure - 1
    lot = ("if", "<=", 1, -arrival - last, arrival * last, extra, 0)
    last = expiry - 1
    rate = ("if", ">=", -1, surcharge + last, -surcharge * last, peak, cents)
    bill = ("*", ("+", regular, lot), rate)
    return n, ("if", "==", 0, 1, -waived, 0, bill)


def _dates(window):
    # Both windows have leading coefficient 1 or -1 and integral roots.
    a, b, c = window[2:5]
    gap = isqrt(b * b - 4 * a * c)
    return (-a * b - gap) // 2, (-a * b + gap) // 2


def direct(n, expr):
    waived = -expr[4]
    _, (_, regular, lot), rate = expr[6]
    opening, base = regular[5][1], regular[6]
    arrival, last_stock = _dates(lot)
    surcharge, last_peak = _dates(rate)
    extra = lot[5]
    peak, cents = rate[5:]
    total = 0
    for day in range(n):
        if day == waived:
            continue
        pallets = max(base, opening - day)
        if arrival <= day <= last_stock:
            pallets += extra
        total += pallets * (peak if surcharge <= day <= last_peak else cents)
    return total
