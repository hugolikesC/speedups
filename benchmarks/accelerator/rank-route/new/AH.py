import random


TITLE = "Matching donated pots for a garden club display"
DESCRIPTION = (
    "A garden club picks up to twelve donated pots with rim diameters closest to "
    "150 mm, preferring less cleanup time in minutes and then earlier donations on ties."
)


def make(n, seed):
    rng = random.Random(seed)
    sizes = (100, 120, 130, 140, 150, 160, 170, 180, 200)
    materials = ("terracotta", "glazed clay", "plastic", "stoneware")
    rows = []
    for index in range(n):
        rim_mm = rng.choice(sizes) + rng.choice((-2, -1, 0, 0, 0, 1, 2))
        cleanup_minutes = rng.choice((0, 0, 1, 2, 3, 5, 8))
        rows.append((rim_mm, cleanup_minutes, rng.choice(materials), f"P{index + 1:04d}"))
    return tuple(rows)


def primary(row):
    return abs(row[0] - 150)


def secondary(row):
    return row[1]


def limit(n):
    return min(n, 12)
