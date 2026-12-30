"""Order a synchronized export of building electricity meters."""

import random


TITLE = "Quarter-hour building meter loads"
DESCRIPTION = "Buildings share one interval start and are sorted by that time, then by average watts derived from two pipe-delimited watt-hour readings."


def make(n, seed):
    rng = random.Random(seed)
    minute = 15 * rng.randrange(96)
    rows = []
    for number in range(1, n + 1):
        # Cumulative meters report in steps of 10 Wh.
        start = 10 * rng.randrange(100_000, 100_000_000)
        end = start + 10 * rng.randrange(1501)
        rows.append((minute, f"B{number:04d}", f"{start}|{end}"))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    start, end = row[2].split("|")
    return 4 * (int(end) - int(start))


def limit(n):
    return None
