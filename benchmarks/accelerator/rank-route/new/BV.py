"""Choose seafront views from a fictional postcard collection."""

import random


TITLE = "Seafront postcards for the 1932 pier opening exhibit"
DESCRIPTION = (
    "A twelve-slot panel shows the seafront around a pier opening in 1932. "
    "Postcards issued closest to 1932 come first, then those with fewer "
    "visible scuffs, keeping catalogue order on ties."
)


def make(n, seed):
    rng = random.Random(seed)
    subjects = ("Beach huts", "Pavilion", "Boat landing", "Promenade",
                "Tidal pool", "North beach", "Bandstand", "Tram terminus")
    scuffs = (0, 0, 1, 1, 1, 2, 2, 3, 4)
    return tuple(
        (f"SF-{i + 1:04d}", rng.randint(1907, 1957),
         rng.choice(scuffs), rng.choice(subjects))
        for i in range(n)
    )


def primary(row):
    return abs(row[1] - 1932)


def secondary(row):
    return row[2]


def limit(n):
    return min(n, 12)
