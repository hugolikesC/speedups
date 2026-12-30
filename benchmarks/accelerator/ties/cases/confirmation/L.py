import random

TITLE = "Spare parts by code and bin stock"
DESCRIPTION = (
    "A shuffled inventory audit lists spare parts in up to two bins each, "
    "ordered by part code and then by increasing units on hand, "
    "with equal counts for the same part kept in scan order."
)


def make(n, seed):
    rng = random.Random(seed)
    rows = []
    for i in range(n):
        part, zone = divmod(i, 2)
        cabinet, drawer = divmod(part, 32)
        code = f"SP-{part + 1:05d}"
        location = f"{'AB'[zone]}{cabinet + 1:03d}-{drawer + 1:02d}"
        rows.append((code, location, rng.randrange(6)))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[2]


def limit(n):
    return None
