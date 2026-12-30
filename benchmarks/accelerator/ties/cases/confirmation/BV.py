"""Choose a compatible hiking pack from one rental restock."""

import random


TITLE = "Hiking pack availability after a shared restock"
DESCRIPTION = (
    "The desk assigns one hiking pack by earliest pickup time, fewest past "
    "rentals and then scan order, with all packs in this batch released together."
)


def make(n, seed):
    rng = random.Random(seed)
    pickup_minute = rng.randrange(8 * 60, 18 * 60, 15)
    rows = [(f"PK-{i + 1:04d}", pickup_minute, rng.randrange(40))
            for i in range(n)]
    # A few neighboring tags are scanned in reverse rack order.
    for i in rng.sample(range(0, n - 1, 2), min(6, n // 16)):
        rows[i], rows[i + 1] = rows[i + 1], rows[i]
    return tuple(rows)


def primary(row):
    return row[1]


def secondary(row):
    return row[2]


def limit(n):
    return 1
