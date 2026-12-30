import random


TITLE = "Rooftop planter bays by shade and tap distance"
DESCRIPTION = (
    "Choose up to six rooftop bays for planters, preferring fewer half-hours "
    "of shade between 9 am and 3 pm. Break ties by the shorter hose route "
    "to a tap at either end of the aisle."
)


def make(n, seed):
    rng = random.Random(seed)
    rows = []
    for start in range(0, n, 16):
        bays = min(16, n - start)
        shared_shade = rng.randrange(7)
        west = rng.randint(1, 6)
        east = rng.randint(1, 6)
        for offset in range(bays):
            # Bay centres are one metre apart along the aisle.
            shade = shared_shade + rng.randrange(5)
            code = f"A{start // 16 + 1:03d}-{offset + 1:02d}"
            rows.append((shade, west + offset, east + bays - 1 - offset, code))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return min(row[1], row[2])


def limit(n):
    return min(n, 6)
