"""Colour options for configurable desk lamps."""

import random


TITLE = "Desk lamp finishes by colour code and arm length"
DESCRIPTION = (
    "The desk lamp catalogue lists base and clamp models by ascending hex paint "
    "code and then arm length in millimetres, preserving catalogue order on ties."
)


def make(n, seed):
    rng = random.Random(seed)
    rows = []
    for colour in rng.sample(range(1 << 24), (n + 3) // 4):
        code = f"#{colour:06X}"
        for length in (320, 480):
            for mount in ("base", "clamp"):
                rows.append((code, length, mount))
    del rows[n:]
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return max(1, n // 10)
