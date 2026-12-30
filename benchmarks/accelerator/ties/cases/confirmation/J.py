"""Bike rental listings for a synthetic city guide."""

import json
import random


TITLE = "City guide bike rental docks by map code"
DESCRIPTION = (
    "The city guide lists dock banks by map code, putting banks with more "
    "available bikes first at shared stops and preserving feed order on ties."
)


def make(n, seed):
    rng = random.Random(seed)
    extra = n // 25
    first = rng.randrange(1, 901)
    stops = range(first, first + n - extra)
    # Some stops have a second bank across the street under the same map code.
    numbers = list(stops) + rng.sample(stops, extra)
    rows = []
    for i, number in enumerate(numbers):
        bank = "A" if i < len(stops) else "B"
        capacity = rng.choice((8, 12, 16, 20, 24, 32))
        bikes = rng.randrange(capacity + 1)
        record = f'{{"bikes":{bikes},"free_docks":{capacity - bikes}}}'
        rows.append((f"D{number:04d}", bank, record))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return -json.loads(row[2])["bikes"]


def limit(n):
    return max(1, n // 100)
