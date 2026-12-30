import random

TITLE = "Dinner service sheets by course time and table"
DESCRIPTION = (
    "The kitchen prints a complete list of plates for each dinner service. "
    "Plates go out by scheduled minute, then by table number, with plates for "
    "the same table and course kept in seat order."
)
_MENU = (
    ("Pea soup", "Fennel salad", "Beetroot tart"),
    ("Mushroom risotto", "Lemon trout", "Roast chicken"),
    ("Pear crumble", "Plum sorbet", "Chocolate mousse"),
)


def make(n, seed):
    rng = random.Random(seed)
    plates = []
    tables = list(range(1, 25))
    opening = 18 * 60
    while len(plates) < n:
        rng.shuffle(tables)
        for table in tables:
            guests = rng.randint(2, 6)
            minute = opening + 5 * rng.randint(2, 11)
            for course, dishes in enumerate(_MENU, 1):
                for seat in range(1, guests + 1):
                    plates.append((minute, table, course, seat, rng.choice(dishes)))
                    if len(plates) == n:
                        return tuple(plates)
                minute += 5 * rng.randint(4, 6)
        opening += 24 * 60
    return tuple(plates)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return None
