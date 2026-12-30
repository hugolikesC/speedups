import random


TITLE = "Vintage camera listings by condition and model"
DESCRIPTION = (
    "Shuffled vintage camera listings sort by condition grade from 1 (mint) to 6 "
    "(parts only), then by model name with case ignored and runs of spaces or "
    "hyphens treated as a single space."
)

_SERIES = (
    ("Avenor Reflex", "35 mm"),
    ("Belparo Twin", "120"),
    ("Corvella Fold", "120"),
    ("Delvico Pocket", "110"),
    ("Orlune Range", "35 mm"),
    ("Trevora Box", "620"),
)


def make(n, seed):
    rng = random.Random(seed)
    rows = []
    for listing in range(1, n + 1):
        series, film = rng.choice(_SERIES)
        name = series + rng.choice((" ", "-", "  ")) + rng.choice(("II", "III", "IV", "S"))
        if rng.randrange(3) == 0:
            name = name.upper()
        grade = rng.choice((1, 2, 2, 3, 3, 3, 4, 4, 5, 6))
        rows.append((grade, name, film, listing))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return " ".join(row[1].casefold().replace("-", " ").split())


def limit(n):
    return max(1, n // 100)
