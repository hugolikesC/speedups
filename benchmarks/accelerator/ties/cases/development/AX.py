import random


TITLE = "Rug colour swatches by dye request and lightness"
DESCRIPTION = (
    "The catalogue sorts rug swatches by increasing dye request number "
    "(zero for stock), then by lightness grade from dark to light, "
    "preserving the newest-first export order on ties."
)


def make(n, seed):
    rng = random.Random(seed)
    custom = 2 * n // 5
    request = rng.randrange(10000, 90000)
    serial = rng.randrange(20000, 99000)
    next_variant = rng.randint(5, 10)
    hues = ("red", "gold", "olive", "blue", "violet", "grey")
    rows = []
    for i in range(n):
        if i >= custom:
            request = 0
        elif i == next_variant:
            # This dye request has a second swatch.
            next_variant += rng.randint(5, 10)
        elif i:
            request -= 1
        rows.append((request, f"R{serial - i:05d}", rng.choice(hues), rng.randint(1, 10)))
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[3]


def limit(n):
    return None
