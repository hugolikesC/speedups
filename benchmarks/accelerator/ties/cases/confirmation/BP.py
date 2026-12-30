"""Room hire quotes for an orchestra rehearsal."""

import random


TITLE = "Orchestra rehearsal rooms for one start time"
DESCRIPTION = (
    "Room offers for a single rehearsal slot rank by start minute and then "
    "by hire fee, preserving the shuffled listing order for equal quotes."
)


def make(n, seed):
    rng = random.Random(seed)
    start = 30 * rng.randint(16, 40)
    # Room ID, minutes after midnight, quoted fee in whole currency units.
    offers = [(room, start, rng.randint(45, 240)) for room in range(1, n + 1)]
    rng.shuffle(offers)
    return tuple(offers)


def primary(row):
    return row[1]


def secondary(row):
    return row[2]


def limit(n):
    return max(1, n // 100)
