import random


TITLE = "Wallpaper cartons for the next loading dock transfer"
DESCRIPTION = (
    "Select up to 24 cartons of wallpaper rolls for the next staging rack, "
    "earliest carrier pickup first. Within each pickup, load heavier cartons "
    "first and keep packing order for equal gross weights."
)


def make(n, seed):
    rng = random.Random(seed)
    pickups = ("09:30", "11:00", "13:30", "15:00", "17:30")
    # Pattern and nominal grams per roll.
    stock = (
        ("Lattice", 690), ("Stripe", 740), ("Pebble", 920),
        ("Chevron", 860), ("Mosaic", 1120), ("Linen", 980),
    )
    carton_grams = (125, 180, 220, 285)
    rows = []
    for number in range(1, n + 1):
        pickup = rng.choice(pickups)
        pattern, grams = rng.choice(stock)
        count = rng.choice((1, 1, 2, 2, 2, 3, 4))
        lot = f"{pattern}-{rng.randrange(1, 13):02d}"
        rows.append((pickup, count, grams, carton_grams[count - 1], lot, number))
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return -(row[1] * row[2] + row[3])


def limit(n):
    return min(24, n)
