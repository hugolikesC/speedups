from random import Random


TITLE = "Packing donated stationery by pickup time and weight"
DESCRIPTION = (
    "Select the next twelve donated stationery lots for a packing cart, "
    "starting with the earliest pickup. Within each pickup, load the heaviest "
    "lots first using the item count and grams per item, keeping intake order on ties."
)


def make(n, seed):
    rng = Random(seed)
    pickups = ("08:30", "10:00", "12:30", "14:00", "16:30")
    # Supply, grams per item, items per pack.
    supplies = (
        ("notebook", 180, 4),
        ("pencil", 6, 12),
        ("folder", 24, 10),
        ("marker", 16, 6),
        ("eraser", 20, 10),
        ("pencil case", 75, 4),
    )
    lots = []
    for serial in range(1, n + 1):
        item, grams, pack = rng.choice(supplies)
        count = pack * rng.randint(1, 6)
        lots.append((rng.choice(pickups), item, count, grams, f"LOT-{serial:04d}"))
    rng.shuffle(lots)
    return tuple(lots)


def primary(row):
    return row[0]


def secondary(row):
    return -(row[2] * row[3])


def limit(n):
    return min(12, n)
