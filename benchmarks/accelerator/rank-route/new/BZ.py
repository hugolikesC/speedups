"""Hanging plans for an exhibition of vintage shop and street signs."""

import random


TITLE = "Vintage sign exhibition wall plans by display area"
DESCRIPTION = (
    "The exhibition crew plans each wall around its largest signs. "
    "The full hanging list follows wall code, then decreasing face area in "
    "square centimetres, keeping intake order for equal areas on the same wall."
)


def make(n, seed):
    rng = random.Random(seed)
    signs = []
    for number in range(1, n + 1):
        wall = f"{rng.choice('ABCD')}{rng.randint(1, 6):02d}"
        width_cm = rng.randrange(30, 211, 10)
        height_cm = rng.randrange(15, 121, 5)
        medium = rng.choice(("painted tin", "enamel", "wood", "etched glass"))
        accession = f"VS-{number:04d}"
        signs.append((wall, width_cm, height_cm, medium, accession))
    return tuple(signs)


def primary(row):
    return row[0]


def secondary(row):
    return -(row[1] * row[2])


def limit(n):
    return None
