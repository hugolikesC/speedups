import random


TITLE = "Garden seed packet restocking by display season"
DESCRIPTION = (
    "A garden centre lists seed packets by display season from spring to winter, "
    "then by unreserved stock minus the shelf target, lowest first."
)

# Retail displays in spring, summer, autumn and winter order.
_DISPLAYS = (
    ("Sweet pea", "Cornflower", "Cosmos"),
    ("Sunflower", "Zinnia", "Marigold"),
    ("Calendula", "Viola", "Pansy"),
    ("Windowsill basil", "Cress", "Indoor parsley"),
)


def make(n, seed):
    rng = random.Random(seed)
    rows = []
    for number in range(1, n + 1):
        season = rng.randrange(len(_DISPLAYS))
        variety = rng.choice(_DISPLAYS[season])
        stock = rng.randint(0, 48)
        reserved = rng.randint(0, min(stock, 8))
        target = rng.choice((6, 12, 18, 24))
        inventory = f"{stock}|{reserved}|{target}"
        rows.append((season, f"PK{number:04d}", variety, inventory))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    stock, reserved, target = map(int, row[3].split("|"))
    return stock - reserved - target


def limit(n):
    return min(n, 64)
