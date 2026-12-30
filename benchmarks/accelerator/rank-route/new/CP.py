"""Morning dispatch for a maker collective with six shared printers."""

import random


TITLE = "Next six jobs for the shared 3D print queue"
DESCRIPTION = (
    "At opening, a maker collective assigns one batch per printer by earliest "
    "pickup day, then shortest total machine time including five minutes per "
    "plate for removal and reset. Tied batches stay in submission order."
)


def make(n, seed):
    rng = random.Random(seed)
    parts = ("cable guide", "spool clip", "dial", "bracket", "drawer divider")
    rows = []
    for ticket in range(1, n + 1):
        days_to_pickup = rng.choices((1, 2, 3, 4, 5), weights=(5, 8, 5, 3, 2))[0]
        minutes_per_plate = rng.randrange(15, 151, 5)
        plates = rng.choice((1, 1, 1, 1, 2, 2, 3))
        rows.append((days_to_pickup, minutes_per_plate, plates, rng.choice(parts), ticket))
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return (row[1] + 5) * row[2]


def limit(n):
    return min(6, n)
