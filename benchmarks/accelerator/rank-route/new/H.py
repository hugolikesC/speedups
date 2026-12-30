import random

TITLE = "Nature exhibition shortlist for landscape frames"
DESCRIPTION = (
    "Select up to 24 nature photographs by jury grade from A to E. "
    "Within each grade, prefer the lowest percentage of image area lost to "
    "a three-by-two landscape crop, rounded down to two decimal places."
)


def make(n, seed):
    rng = random.Random(seed)
    formats = ((6048, 4032), (5472, 3648), (4608, 3456),
               (4032, 3024), (5760, 3240), (3600, 3600))
    themes = ("reef", "marsh", "forest", "desert", "alpine")
    rows = []
    for number in range(1, n + 1):
        grade = rng.choice("ABBCCCCDDE")
        width, height = rng.choice(formats)
        if rng.randrange(3) == 0:  # Some submissions already have a custom crop.
            width -= rng.randrange(0, width // 5, 6)
            height -= rng.randrange(0, height // 5, 6)
        if rng.randrange(4) == 0:
            width, height = height, width
        catalogue_id = f"{rng.choice(themes)}-{number:04d}"
        rows.append((grade, width, height, catalogue_id))
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    # The retained area fraction is the smaller cross product over the larger.
    a, b = 2 * row[1], 3 * row[2]
    return 10_000 * abs(a - b) // max(a, b)


def limit(n):
    return min(n, 24)
