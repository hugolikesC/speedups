from datetime import date
from random import Random


TITLE = "Opening page of a commemorative stamp album"
DESCRIPTION = (
    "Fill the twenty mounts on the first album page with the earliest issues "
    "of a fictional postal service, ordering stamps from each date by increasing "
    "face value in cents. Tied copies keep their intake order."
)


def make(n, seed):
    rng = Random(seed)
    first = date(1950, 1, 1).toordinal()
    stop = date(2000, 1, 1).toordinal()
    rows = []
    for accession in range(1, n + 1):
        # A packet usually contains several stamps from the same issue.
        if not rows or rng.randrange(4) == 0:
            issued = date.fromordinal(rng.randrange(first, stop)).isoformat()
        cents = rng.choice((1, 2, 3, 5, 10, 15, 20, 25, 50))
        marking = rng.choice(("unused", "light cancel", "heavy cancel"))
        rows.append((issued, cents, marking, accession))
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return min(n, 20)
