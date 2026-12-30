"""Air and ground temperatures in tenths of a degree Celsius."""

import random

TITLE = "Weather chart readings by minute and station"
DESCRIPTION = "The chart orders minute readings and less frequent observations from a second station by elapsed minute, then by station name with case and spacing normalized."


def make(n, seed):
    rng = random.Random(seed)
    air = rng.randrange(90, 220)
    minute = 0
    rows = []
    while len(rows) < n:
        minute += 1
        air = max(-100, min(380, air + rng.randrange(-1, 2)))
        rows.append((minute, "Ridge Plot", "air", air))
        # The two Lower Field feeds use different spellings of the same site.
        if minute % 30 == 0 and len(rows) < n:
            rows.append((minute, "Lower Field", "air", air - rng.randrange(2, 8)))
        if minute % 60 == 0 and len(rows) < n:
            rows.append((minute, " LOWER  FIELD ", "ground", air + rng.randrange(-20, 11)))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return " ".join(row[1].split()).casefold()


def limit(n):
    return None
