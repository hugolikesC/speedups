import random


TITLE = "Art shop shelf refills for one restock cart"
DESCRIPTION = (
    "An art shop selects up to twelve shelf refills for a cart. "
    "Shelves with the fewest whole hours of stock left at the sales rate "
    "over the last 48 trading hours come first, with ties by aisle number."
)


def make(n, seed):
    rng = random.Random(seed)
    # Each aisle has a product family and a standard display capacity.
    aisles = (
        ("pencil", 36), ("marker", 24), ("pastel", 18), ("ink", 8),
        ("brush", 12), ("gouache", 10), ("eraser", 30), ("chalk", 16),
    )
    rows = []
    for i in range(n):
        aisle = rng.randrange(1, len(aisles) + 1)
        family, capacity = aisles[aisle - 1]
        # Eligible displays are at most half full and have enough reserve stock.
        on_shelf = rng.randint(0, capacity // 2)
        sold = rng.randint(1, 2 * capacity)
        sku = f"{family}-{i + 1:04d}"
        rows.append((aisle, on_shelf, sold, sku, capacity - on_shelf))
    return tuple(rows)


def primary(row):
    return 48 * row[1] // row[2]


def secondary(row):
    return row[0]


def limit(n):
    return min(n, 12)
