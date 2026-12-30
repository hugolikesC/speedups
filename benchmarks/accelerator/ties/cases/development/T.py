import random


TITLE = "Flower varieties by delivery day"
DESCRIPTION = (
    "A wholesale flower market sorts shuffled lots by variety code and then by "
    "delivery day within the week, preserving intake order when both match."
)


def make(n, seed):
    rng = random.Random(seed)
    first_code = rng.randrange(10000, 90000)
    # Two lots per variety, with a possible single lot at the end of the catalog.
    # Each lot records the variety, delivery day, lot number and bunch count.
    rows = [
        (f"FV{first_code + i // 2}", rng.randint(1, 7), i + 1, rng.randint(4, 40))
        for i in range(n)
    ]
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return max(1, n // 10)
