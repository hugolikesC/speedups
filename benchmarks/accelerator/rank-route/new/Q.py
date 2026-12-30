import random


TITLE = "Spare clock arbor shims for adjusting end play"
DESCRIPTION = (
    "A clockmaker shortlists up to five shims of the correct bore to reduce "
    "arbor end play by 150 micrometres. The closest mean thickness comes "
    "first, with smaller thickness variation around the rim breaking ties."
)


def make(n, seed):
    rng = random.Random(seed)
    rows = []
    for i in range(n):
        nominal = rng.choice((100, 125, 150, 175, 200))
        mean_um = nominal + rng.randint(-3, 3)
        spread_um = rng.randint(0, 4)
        rows.append((mean_um, spread_um, f"SH-{i + 1:04d}"))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return abs(row[0] - 150)


def secondary(row):
    return row[1]


def limit(n):
    return min(n, 5)
