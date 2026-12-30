"""One tag per pot, issued in small batches from the same nursery bay."""

import random

TITLE = "Potted tree dispatch by truck departure and nursery aisle"
DESCRIPTION = (
    "Fill a 24-slot trolley with potted saplings, starting with the earliest "
    "truck departure. Within each departure, follow the aisles in order, "
    "visiting bays 1 to 12 in odd aisles and 12 to 1 in even aisles."
)

# Truck departure times in minutes after midnight and one crop per aisle.
DEPARTURES = (390, 435, 480, 540, 600, 660, 750, 810, 870, 930)
CROPS = ("Birch", "Rowan", "Alder", "Maple", "Oak", "Beech")


def make(n, seed):
    rng = random.Random(seed)
    pots = []
    while len(pots) < n:
        departure = rng.choice(DEPARTURES)
        aisle = rng.randint(1, len(CROPS))
        bay = rng.randint(1, 12)
        quantity = min(rng.randint(1, 6), n - len(pots))
        for _ in range(quantity):
            tag = f"PT-{len(pots) + 1:05d}"
            pots.append((departure, aisle, bay, CROPS[aisle - 1], tag))
    return tuple(pots)


def primary(row):
    return row[0]


def secondary(row):
    aisle, bay = row[1], row[2]
    return 12 * (aisle - 1) + (bay - 1 if aisle % 2 else 12 - bay)


def limit(n):
    return min(24, n)
