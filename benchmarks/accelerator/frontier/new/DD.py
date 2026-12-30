import random

TITLE = "Community book exchange refill lists by delivery route"
DESCRIPTION = (
    "Group all active book exchanges by delivery route for the weekly refill list. "
    "Within each route, put the fewest whole days of stock first, using last week's "
    "pickup rate and keeping registration order on ties."
)

DISTRICTS = ("Bluff", "Canal", "Dune", "Grove", "Hill", "Lake", "Park", "Vale")


def make(n, seed):
    rng = random.Random(seed)
    rows = []
    for number in range(1, n + 1):
        route = f"{rng.choice(DISTRICTS)}-{rng.randint(1, 16):02d}"
        capacity = rng.choice((12, 18, 24, 30, 36, 48))
        on_shelf = rng.randint(0, capacity)
        taken_last_week = rng.randint(1, capacity)
        rows.append((route, on_shelf, taken_last_week, capacity, f"BX-{number:04d}"))
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return 7 * row[1] // row[2]


def limit(n):
    return None
