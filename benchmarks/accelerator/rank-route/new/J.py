"""Advance bookings for a campsite that rents tents in matching sets."""

import random


TITLE = "Campsite tent hire requests for the packing board"
DESCRIPTION = (
    "The packing board shows the next twelve tent hire requests by collection day. "
    "For each day, staff pack orders with more sleeping places first and keep "
    "booking order for ties."
)


def make(n, seed):
    rng = random.Random(seed)
    requests = []
    for number in range(1, n + 1):
        # The 24-week season starts on a Monday. Most arrivals are on
        # Fridays and Saturdays, regardless of when the booking was made.
        week = rng.randrange(24)
        day = 7 * week + rng.choice((1, 2, 3, 4, 5, 5, 5, 5, 6, 6, 6, 7))
        tents = rng.choice((1, 1, 1, 1, 1, 1, 2, 2, 3, 4))
        places_per_tent = rng.choice((2, 2, 3, 4, 4, 6))
        nights = rng.choice((1, 2, 2, 2, 3, 3, 4, 7))
        requests.append((day, tents, places_per_tent, nights, f"T{number:05d}"))
    return tuple(requests)


def primary(row):
    return row[0]


def secondary(row):
    return -(row[1] * row[2])


def limit(n):
    return min(n, 12)
