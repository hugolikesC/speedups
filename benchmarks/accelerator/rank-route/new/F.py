"""Eligible trucks in permit register order for the seventh market of the season."""

import random

TITLE = "Food truck parking at the weekly market"
DESCRIPTION = (
    "Eight identical bays go first to trucks with the most consecutive weeks "
    "on the waiting list, with priority capped at four weeks. Earlier requests "
    "break ties by minute, then permit register order decides."
)


def make(n, seed):
    rng = random.Random(seed)
    rows = []
    for i in range(n):
        permit = f"FT-{i + 1:04d}"
        weeks = rng.choice((0, 0, 0, 1, 1, 2, 2, 3, 4, 5, 6))
        # Some trucks apply as soon as the two-hour window opens.
        minute = rng.randrange(10 if rng.randrange(3) == 0 else 120)
        rows.append((permit, weeks, minute))
    return tuple(rows)


def primary(row):
    return -min(row[1], 4)


def secondary(row):
    return row[2]


def limit(n):
    return min(n, 8)
