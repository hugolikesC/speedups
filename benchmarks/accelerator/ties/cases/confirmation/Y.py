"""Factory tool bookings for an eight-week calibration schedule."""

import random


TITLE = "Factory tool calibration queue by week and fixture"
DESCRIPTION = (
    "The calibration desk selects up to 20 tools from a shuffled intake by earliest "
    "due week, then lowest fixture number, preserving intake order on ties."
)


def make(n, seed):
    rng = random.Random(seed)
    # Asset tag, weeks until calibration, required fixture number.
    rows = [
        (f"TL-{serial:04d}", rng.randrange(8), rng.randint(1, 6))
        for serial in range(1, n + 1)
    ]
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[1]


def secondary(row):
    return row[2]


def limit(n):
    return min(20, n)
