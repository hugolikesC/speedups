"""A cafe catalogue with recent order durations for each offer."""

import random


TITLE = "Cafe menu by price band and recent preparation time"
DESCRIPTION = (
    "Discounted cafe offers are ordered by ascending ten-won price band, then "
    "by shorter preparation time with more weight on the latest of three orders."
)


def make(n, seed):
    rng = random.Random(seed)
    rows = []
    for band in rng.sample(range(150, 4350), (n + 1) // 2):
        if band < 650:
            names, base = ("Latte", "Iced tea"), 2
        elif band < 1500:
            names, base = ("Toast set", "Bagel set"), 5
        elif band < 2600:
            names, base = ("Lunch for two", "Brunch for two"), 8
        else:
            names, base = ("Pastry platter", "Sandwich tray"), 12
        for name in names:
            if len(rows) == n:
                break
            won = 10 * band + rng.randrange(10)
            minutes = tuple(rng.randint(base, base + 4) for _ in range(3))
            rows.append((len(rows), name, won, minutes))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[2] // 10


def secondary(row):
    oldest, middle, latest = row[3]
    return oldest + 2 * middle + 3 * latest


def limit(n):
    return max(1, n // 100)
