"""Total daylight pier access fees for a scheduled boat service, in cents.

The pier uses a fixed seasonal timetable with 48 half-hour slots per day.
Sunset starts slot zero. Access is free until dawn, when the first paid
slot begins. A negative first arrival is measured before the first sunset.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    gap = rng.randint(1, 12)
    first_arrival = rng.randint(-24, 23)
    last_dark_slot = rng.randint(15, 31)
    fee_cents = 25 * rng.randint(4, 16)
    return n, gap, first_arrival, last_dark_slot, fee_cents


def total(n, gap, first_arrival, last_dark_slot, fee_cents):
    total = 0
    for i in range(n):
        if (gap * i + first_arrival) % 48 > last_dark_slot:
            total += fee_cents
    return total


def check(n, gap, first_arrival, last_dark_slot, fee_cents):
    """Count paid arrivals by tracking the time left until the next sunset."""
    daylight_slots = 48 - (last_dark_slot + 1)
    until_sunset = -first_arrival if first_arrival < 0 else 48 - first_arrival
    paid = 0
    for _ in range(n):
        if until_sunset <= daylight_slots:
            paid += 1
        until_sunset -= gap
        if until_sunset <= 0:
            until_sunset += 48
    return paid * fee_cents
