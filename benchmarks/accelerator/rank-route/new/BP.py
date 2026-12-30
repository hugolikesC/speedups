"""Queue audio clips at marked points along a city walk."""

import random


TITLE = "Audio stops along a city walking trail"
DESCRIPTION = (
    "Build the full playback queue by trail section, then by metres from "
    "the start of that section. Recordings at the same marker keep their "
    "submission order."
)


def make(n, seed):
    rng = random.Random(seed)
    # Each section has its own set of markers spaced 25 metres apart.
    markers = tuple(rng.randint(8, 20) for _ in range(rng.randint(6, 14)))
    recordings = []
    for number in range(1, n + 1):
        section = rng.randrange(len(markers))
        offset = 25 * rng.randrange(markers[section])
        source = rng.choice(("museum", "library", "gallery"))
        recordings.append((section + 1, offset, f"{source}-{number:04d}"))
    return tuple(recordings)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return None
