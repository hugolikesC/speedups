from random import Random


TITLE = "Bookcloth remnants for a twelve-seat binding workshop"
DESCRIPTION = (
    "Each remnant has enough bookcloth for one 360 by 250 mm cover. "
    "The workshop takes up to twelve pieces in order of increasing area "
    "to minimize offcuts, breaking ties by shelf code."
)


def make(n, seed):
    rng = Random(seed)
    rows = []
    for ticket in range(1, n + 1):
        width_mm = rng.randrange(360, 481, 5)
        height_mm = rng.randrange(250, 351, 5)
        shelf = f"{rng.choice('ABCD')}{rng.randint(1, 12):02d}"
        rows.append((width_mm, height_mm, shelf, f"BC-{ticket:04d}"))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0] * row[1]


def secondary(row):
    return row[2]


def limit(n):
    return min(n, 12)
