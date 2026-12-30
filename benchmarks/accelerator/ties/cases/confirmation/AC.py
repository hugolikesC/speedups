"""Sort a weekly recycling collection manifest."""

import random


TITLE = "Weekday recycling pickups by collection site"
DESCRIPTION = (
    "Recycling bin records arrive in reverse weekday order and sort by pickup day "
    "and then by site name after case folding and whitespace normalization."
)

_DISTRICTS = ("North", "South", "East", "West", "Central", "Upper", "Lower")
_SITES = ("Market Square", "Bus Depot", "Library", "Sports Hall", "Station",
          "Arts Centre", "Shopping Arcade", "Community Hall")
_MATERIALS = ("glass", "paper", "cans", "plastic")


def make(n, seed):
    rng = random.Random(seed)
    daily, extra = divmod(n, 5)
    rows = []
    for day in range(5, 0, -1):
        for _ in range(daily + (day <= extra)):
            gap = rng.choice((" ", " ", "  ", "\t"))
            site = rng.choice(_DISTRICTS) + gap + rng.choice(_SITES)
            style = rng.randrange(4)
            if style == 0:
                site = site.upper()
            elif style == 1:
                site = " " + site.lower() + " "
            # One row per bin, with Monday numbered 1.
            rows.append((day, site, rng.choice(_MATERIALS), len(rows) + 1))
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return " ".join(row[1].casefold().split())


def limit(n):
    return None
