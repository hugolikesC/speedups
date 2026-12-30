"""Shortlist cotton remnants that can supply one patchwork square."""

import random


TITLE = "Patchwork remnants by spare area and storage bin"
DESCRIPTION = (
    "For a 12 cm square, show up to eight eligible remnants that leave "
    "the least spare area after cutting. Break ties by bin code along "
    "the picking route, then by inventory order."
)


def make(n, seed):
    rng = random.Random(seed)
    rows = []
    for tag in range(1, n + 1):
        # Both usable dimensions already include room for the full cut.
        width = rng.randrange(12, 33)
        length = rng.randrange(12, 46)
        bin_code = f"{rng.choice('ABCDEF')}{rng.randrange(1, 13):02d}"
        pattern = rng.choice(("solid", "stripe", "dot", "gingham", "floral"))
        rows.append((width, length, bin_code, pattern, f"R{tag:04d}"))
    return tuple(rows)


def primary(row):
    return row[0] * row[1] - 144


def secondary(row):
    return row[2]


def limit(n):
    return min(n, 8)
