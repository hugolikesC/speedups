import random


TITLE = "Bakery tasting trays by serving round and table route"
DESCRIPTION = (
    "Load an eight-shelf cart with trays for the earliest tasting rounds first. "
    "Each round visits tables 1 to 6 in the first aisle, 6 to 1 in the "
    "second and 1 to 6 in the third, keeping kitchen check-in order at each stop."
)

_MENU = (
    ("Oat loaf", "Milk roll"),
    ("Butter braid", "Croissant"),
    ("Apple tart", "Berry turnover"),
    ("Chocolate twist", "Cocoa bun"),
)


def make(n, seed):
    rng = random.Random(seed)
    trays = []
    remaining = 0
    for ticket in range(1, n + 1):
        if not remaining:
            serving = rng.randint(1, len(_MENU))
            pastry = rng.choice(_MENU[serving - 1])
            remaining = rng.randint(2, 6)
        aisle = rng.randint(1, 3)
        table = rng.randint(1, 6)
        portions = rng.choice((6, 8, 10, 12))
        trays.append((serving, aisle, table, pastry, portions, ticket))
        remaining -= 1
    return tuple(trays)


def primary(row):
    return row[0]


def secondary(row):
    aisle, table = row[1], row[2]
    return 6 * (aisle - 1) + (table if aisle % 2 else 7 - table)


def limit(n):
    return min(n, 8)
