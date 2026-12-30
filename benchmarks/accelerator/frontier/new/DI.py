"""A furniture workshop collects drawer pulls from dismantled cabinets."""

import random


TITLE = "Matching reclaimed drawer pulls by hole spacing and appearance"
DESCRIPTION = (
    "A furniture workshop groups reclaimed drawer pulls into matching sets. "
    "Sort by the distance between screw holes in millimetres, then by the "
    "profile and finish label, keeping collection order within each set."
)


def make(n, seed):
    rng = random.Random(seed)
    rows = []
    cabinet = 0
    while len(rows) < n:
        cabinet += 1
        spacing = rng.choice((64, 76, 96, 96, 128, 128, 160, 192))
        profile = rng.choice(("Bow", "Flat bar", "Round bar", "Square bridge"))
        finish = rng.choice(("aged bronze", "brushed brass", "chrome",
                             "matte black", "satin nickel"))
        label = f"{profile} - {finish}"
        count = min(n - len(rows), rng.choice((2, 3, 4, 4, 6, 8)))
        for drawer in range(1, count + 1):
            rows.append((spacing, label, cabinet, drawer))
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return None
