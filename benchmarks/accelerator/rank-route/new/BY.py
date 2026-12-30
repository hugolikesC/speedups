from random import Random


TITLE = "Market garden pick list by van departure and bed route"
DESCRIPTION = (
    "A market garden prints the next 24 produce box requests in order of van departure. "
    "For each van, pickers visit beds in number order, walking odd beds from bay 1 "
    "to 20 and even beds in reverse, with requests at each stop kept in entry order."
)


def make(n, seed):
    rng = Random(seed)
    crops = (
        "Carrots", "Radishes", "Beets", "Turnips", "Spring onions", "Spinach",
        "Kale", "Chard", "Parsley", "Dill", "Cilantro", "Basil",
    )
    beds = range(1, len(crops) + 1)
    rows = []
    box = 0
    while len(rows) < n:
        box += 1
        tag = f"BX{box:04d}"
        departure = rng.choice((420, 510, 630, 810))  # Minutes after midnight.
        for bed in rng.sample(beds, rng.randint(3, 7)):
            bay = rng.randint(1, 20)
            bunches = rng.randint(1, 3)
            rows.append((departure, bed, bay, crops[bed - 1], bunches, tag))
            if len(rows) == n:
                break
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    bed, bay = row[1], row[2]
    return (bed - 1) * 20 + (bay - 1 if bed % 2 else 20 - bay)


def limit(n):
    return min(n, 24)
