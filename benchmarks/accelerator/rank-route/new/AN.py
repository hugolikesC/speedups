import random


TITLE = "Paint chips for a warm linen sample card"
DESCRIPTION = (
    "A six-chip sample card shows the nearest paint colours to a linen swatch "
    "at CIELAB (78, 4, 12). Chips rank by increasing squared colour distance, "
    "then by days until collection."
)


def make(n, seed):
    rng = random.Random(seed)
    first_strip = rng.randrange(1000, 8000)
    rows = []
    # Each catalogue strip runs from a base shade to progressively paler tints.
    for start in range(0, n, 6):
        base = rng.randint(55, 69)
        a = rng.randint(-6, 16)
        b = rng.randint(2, 28)
        for tint in range(min(6, n - start)):
            lightness = base + 5 * tint
            strength = 8 - tint
            red_green = (a * strength + 4) // 8
            yellow_blue = (b * strength + 4) // 8
            days = rng.choice((0, 0, 0, 1, 2, 5))
            code = f"LN-{first_strip + start // 6}-{tint + 1}"
            rows.append((days, lightness, red_green, yellow_blue, code))
    return tuple(rows)


def primary(row):
    return (row[1] - 78) ** 2 + (row[2] - 4) ** 2 + (row[3] - 12) ** 2


def secondary(row):
    return row[0]


def limit(n):
    return min(6, n)
