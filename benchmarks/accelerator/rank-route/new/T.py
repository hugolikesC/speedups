import random


TITLE = "Stage prop returns by storage aisle and bay"
DESCRIPTION = (
    "The crew fills a twelve-slot cart with returned hand props in ascending aisle "
    "order, visiting bays from low to high in odd aisles and high to low in even "
    "aisles. Props for the same bay keep their check-in order."
)


def make(n, seed):
    rng = random.Random(seed)
    aisles = (
        ("ledger", "atlas", "songbook", "journal"),
        ("letter", "postcard", "scroll", "map"),
        ("mug", "goblet", "teacup", "tankard"),
        ("tray", "saucer", "bowl", "plate"),
        ("wooden apple", "wax pear", "foam loaf", "painted peach"),
        ("coin purse", "satchel", "pouch", "wallet"),
        ("fan", "lace glove", "scarf", "ribbon"),
        ("figurine", "trinket box", "vase", "ornament"),
    )
    rows = []
    for tag in range(1, n + 1):
        aisle = rng.randint(1, len(aisles))
        bay = rng.randint(1, 20)
        prop = rng.choice(aisles[aisle - 1])
        rows.append((aisle, bay, prop, f"PR{tag:05d}"))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[1] if row[0] % 2 else -row[1]


def limit(n):
    return min(n, 12)
