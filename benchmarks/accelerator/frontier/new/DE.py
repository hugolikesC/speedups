"""Arrival order breaks ties between equally urgent telescope requests."""

import random

TITLE = "Telescope queue by priority and time left to start"
DESCRIPTION = (
    "Shortlist up to twelve telescope observations that can start now. "
    "Lower priority numbers come first, then the sequences with the least "
    "time left to start and still finish within their visibility windows."
)


def make(n, seed):
    rng = random.Random(seed)
    rows = []
    for ticket in range(1, n + 1):
        priority = rng.choice((1, 2, 2, 3, 3, 3, 4, 4))
        frames = rng.choice((1, 2, 3, 5))
        exposure = rng.choice((30, 60, 90, 120, 180, 300))
        # Visibility ends on a five-minute grid. Keep only feasible sequences.
        first_slot = (frames * (exposure + 5) + 299) // 300
        closes = 300 * rng.randint(first_slot, 48)
        field = f"Field-{rng.randint(1, 1200):04d}"
        band = rng.choice(("clear", "red", "green", "blue"))
        rows.append((priority, closes, frames, exposure, field, band, ticket))
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    # Seconds until the latest start, including five seconds to read each frame.
    return row[1] - row[2] * (row[3] + 5)


def limit(n):
    return min(n, 12)
