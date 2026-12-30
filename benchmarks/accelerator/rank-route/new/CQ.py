"""Plan the hanging order for a gallery of antique maps."""

import random


TITLE = "Antique map exhibition by gallery and publication period"
DESCRIPTION = (
    "Arrange all maps in gallery route order, then by the midpoint of each "
    "map's estimated publication interval. Keep catalogue order on ties."
)


def make(n, seed):
    rng = random.Random(seed)
    galleries = (
        ("Sea charts", 1550),
        ("River surveys", 1620),
        ("Street plans", 1590),
        ("Postal routes", 1700),
        ("Railway maps", 1840),
    )
    rows = []
    for i in range(n):
        gallery = rng.randrange(len(galleries))
        theme, first_year = galleries[gallery]
        year = rng.randrange(first_year, 1910)
        if rng.randrange(4) == 0:
            # Some catalogue entries date the print only to a decade.
            earliest = year - year % 10
            latest = earliest + 9
        else:
            earliest = latest = year
        shelfmark = f"{rng.choice('ABCDEFGH')}-{i + 1:04d}"
        rows.append((shelfmark, gallery + 1, earliest, latest, theme))
    return tuple(rows)


def primary(row):
    return row[1]


def secondary(row):
    # Twice the midpoint preserves half-year differences exactly.
    return row[2] + row[3]


def limit(n):
    return None
