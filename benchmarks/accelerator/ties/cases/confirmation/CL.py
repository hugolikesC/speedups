"""Queue estimates for a regional ski lift directory."""

import random


TITLE = "Ski lift queues by estimate source and wait time"
DESCRIPTION = (
    "The directory groups shuffled lift estimates by source, with live sensors "
    "first, then staff reports and historical averages, and ranks each group "
    "by increasing wait in tenths of a second."
)


def make(n, seed):
    rng = random.Random(seed)
    rows = []
    for lift in range(n):
        report = rng.randrange(100)
        if report < 90:
            source = 0
            wait = rng.randrange(24001)
        elif report < 98:
            source = 1
            wait = 600 * rng.randrange(41)  # Whole minutes.
        else:
            source = 2
            wait = 3000 * rng.randrange(9)  # Five-minute bands.
        rows.append((lift, source, wait))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[1]


def secondary(row):
    return row[2]


def limit(n):
    return None
