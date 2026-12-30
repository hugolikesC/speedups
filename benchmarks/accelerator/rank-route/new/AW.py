import random


TITLE = "Sleeping bags for the compact gear display"
DESCRIPTION = (
    "The outfitter fills twelve display slots with sleeping bags ordered by "
    "smallest packed volume in litres, then lightest combined bag and sack "
    "weight in grams. Tied colours keep their catalogue order."
)


def make(n, seed):
    rng = random.Random(seed)
    colours = ("Pine", "Slate", "Amber", "Rust", "Indigo")
    rows = []
    model = 0
    while len(rows) < n:
        model += 1
        litres = rng.randint(4, 18)
        bag_g = 80 * litres + rng.randrange(180, 451, 10)
        sack_g = rng.choice((35, 45, 60, 80))
        variants = min(rng.randint(1, 3), n - len(rows))
        for colour in rng.sample(colours, variants):
            rows.append((litres, bag_g, sack_g, colour, f"SB-{model:04d}"))
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[1] + row[2]


def limit(n):
    return min(n, 12)
