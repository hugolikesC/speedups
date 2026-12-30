"""Optional stops along a numbered public art trail."""

import random


TITLE = "Short detours on a self-guided public art walk"
DESCRIPTION = (
    "The guide ranks optional art stops by the time to walk out and back "
    "and hear one audio clip, rounded up to whole minutes. It shows the "
    "five shortest detours, favoring earlier trail junctions on ties."
)


def make(n, seed):
    rng = random.Random(seed)
    stops = []
    for number in range(1, n + 1):
        junction = rng.randint(1, 24)
        one_way_seconds = rng.randrange(15, 361, 15)
        clip_seconds = rng.randint(30, 180)
        stops.append((junction, one_way_seconds, clip_seconds, f"ART-{number:04d}"))
    return tuple(stops)


def primary(row):
    return (2 * row[1] + row[2] + 59) // 60


def secondary(row):
    return row[0]


def limit(n):
    return min(n, 5)
