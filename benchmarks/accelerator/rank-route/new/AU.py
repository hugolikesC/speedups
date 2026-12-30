import random


TITLE = "Hiking map loops closest to six kilometres"
DESCRIPTION = (
    "A trail map shows up to eight loop hikes closest to six kilometres in length. "
    "Equally close routes with less total ascent come first, with catalogue order breaking remaining ties."
)


def make(n, seed):
    rng = random.Random(seed)
    rows = []
    for i in range(n):
        length_m = 100 * (rng.randint(5, 70) + rng.randint(5, 70))
        ascent_m = 10 * rng.randint(0, length_m // 120)
        surface = rng.choice(("gravel", "packed earth", "rock", "mixed"))
        rows.append((f"LOOP-{i + 1:04d}", length_m, ascent_m, surface))
    return tuple(rows)


def primary(row):
    return abs(row[1] - 6000)


def secondary(row):
    return row[2]


def limit(n):
    return min(n, 8)
