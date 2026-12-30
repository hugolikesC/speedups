"""Bookings for portable lighting at a four-day festival."""

import random

TITLE = "Festival light rig assignments for the next delivery cart"
DESCRIPTION = (
    "Assign up to eight portable light rigs to the next festival delivery cart. "
    "Rank requests by departure deadline, earliest first, allowing for travel "
    "and setup, then by stage name to group deliveries."
)

# Travel minutes from the depot and setup minutes per rig.
STAGES = (("Kite Hall", 5), ("Reed Court", 10), ("Ferry Lawn", 15),
          ("Alder Bowl", 10), ("Pond Deck", 15), ("Canopy Tent", 5))
RIGS = (("Wash bar", 10), ("Floor spots", 15),
        ("Backlight pair", 20), ("Side lights", 15))


def make(n, seed):
    rng = random.Random(seed)
    rows = []
    while len(rows) < n:
        stage, travel = rng.choice(STAGES)
        # An act requests one to four rigs for a shared half-hour time slot.
        cue = rng.randrange(4) * 1440 + rng.randrange(20, 47) * 30
        for _ in range(min(n - len(rows), rng.randint(1, 4))):
            rig, setup = rng.choice(RIGS)
            tag = f"L{len(rows) + 1:04d}"
            rows.append((stage, cue, travel, setup, rig, tag))
    return tuple(rows)


def primary(row):
    return row[1] - row[2] - row[3]


def secondary(row):
    return row[0]


def limit(n):
    return min(n, 8)
