import random


TITLE = "Bread tray deadlines for morning delivery rounds"
DESCRIPTION = (
    "The oven board shows the next twelve trays by latest start time, allowing for "
    "baking, cooling and bagging four loaves per minute before van loading. "
    "Earlier van loading times break ties."
)


def make(n, seed):
    rng = random.Random(seed)
    # Bread, baking minutes, cooling minutes and tray capacity.
    recipes = (
        ("White tin", 30, 60, 8),
        ("Wholemeal", 35, 70, 8),
        ("Rye", 45, 90, 8),
        ("Sourdough", 40, 85, 6),
        ("Ciabatta", 25, 45, 12),
    )
    rows = []
    for ticket in range(1, n + 1):
        # Three loading bays serve a new set of routes every quarter hour.
        route = rng.randrange(48)
        loading = 330 + 15 * (route // 3)
        bread, bake, cool, capacity = rng.choice(recipes)
        loaves = rng.randint(capacity // 2, capacity)
        rows.append((loading, bake, cool, loaves, bread, f"R{route + 1:02d}", f"T{ticket:04d}"))
    return tuple(rows)


def primary(row):
    loading, bake, cool, loaves, _, _, _ = row
    return loading - bake - cool - (loaves + 3) // 4


def secondary(row):
    return row[0]


def limit(n):
    return min(n, 12)
