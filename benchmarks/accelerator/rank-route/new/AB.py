import random

TITLE = "Comic fair table directory in walking order"
DESCRIPTION = (
    "The full directory leads visitors through aisles in numerical order, "
    "with table numbers rising in odd aisles and falling in even aisles. "
    "Exhibitors sharing a table stay in registration order."
)

_DISPLAYS = (
    "Mini comics", "Anthologies", "Art prints", "Graphic novels",
    "Sketchbooks", "Comic strips", "Zines", "Original artwork",
)


def make(n, seed):
    rng = random.Random(seed)
    fair = rng.randrange(100, 1000)
    places = []
    index = 0
    while len(places) < n:
        aisle, table = divmod(index, 24)
        place = (aisle + 1, table + 1)
        places.append(place)
        if len(places) < n and rng.randrange(4) == 0:
            places.append(place)
        index += 1

    # Assign floor positions to exhibitors in registration order.
    rng.shuffle(places)
    return tuple(
        (f"CF{fair}-{number:04d}", aisle, table, rng.choice(_DISPLAYS))
        for number, (aisle, table) in enumerate(places, 1)
    )


def primary(row):
    return row[1]


def secondary(row):
    return row[2] if row[1] % 2 else -row[2]


def limit(n):
    return None
