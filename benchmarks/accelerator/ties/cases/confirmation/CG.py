from random import Random


TITLE = "Campaign level unlocks across four routes"
DESCRIPTION = (
    "The campaign menu lists levels from four routes by required stars and "
    "then by difficulty, preserving import order for ties."
)


def make(n, seed):
    rng = Random(seed)
    routes = ("Canopy", "Harbor", "Ruins", "Summit")
    rows = []
    for i in range(n):
        # Every three stars unlock one level on each route.
        tier, route = divmod(i, 4)
        level = tier + 1
        rows.append((routes[route], level, 3 * level, rng.randint(1, 3)))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[2]


def secondary(row):
    return row[3]


def limit(n):
    return max(1, n // 100)
