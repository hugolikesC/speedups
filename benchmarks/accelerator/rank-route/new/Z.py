"""Pick clean dog blankets for a rescue centre's linen trolley."""

import random


TITLE = "Rescue centre dog blanket rotation"
DESCRIPTION = (
    "Volunteers load up to 24 clean dog blankets onto a trolley, taking the "
    "earliest shelving day first. Within each day they choose blankets with "
    "fewer lifetime washes to spread wear across the stock."
)


def make(n, seed):
    rng = random.Random(seed)
    rows = []
    for i in range(n):
        shelved_day = rng.randint(1, 21)
        washes = rng.randint(1, 80)
        shelf = f"{rng.choice('ABCD')}{rng.randint(1, 8):02d}"
        tag = f"BL-{i + 1:04d}"
        rows.append((shelved_day, washes, shelf, tag))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return min(24, n)
