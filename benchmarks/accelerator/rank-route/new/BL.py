import random


TITLE = "Market stall tea tins for the next refill tray"
DESCRIPTION = (
    "The stall's refill tray holds six tea tins. Tins with the fewest whole "
    "tasting pots left go first, with ties settled by shelf bay number from "
    "lowest to highest and then by scan order."
)


def make(n, seed):
    rng = random.Random(seed)
    # Blend and grams of loose tea used for one tasting pot.
    blends = (
        ("Harbour Breakfast", 6), ("Pear Orchard", 5),
        ("Copper Lantern", 4), ("Market Chai", 7),
        ("Cloud Terrace", 5), ("Evening Ferry", 4),
        ("Golden Dusk", 6), ("Apricot Lane", 5),
    )
    rows = []
    for serial in range(1, n + 1):
        blend, grams_per_pot = rng.choice(blends)
        bay = rng.randint(1, 8)
        grams_left = rng.randint(0, 100)
        rows.append((bay, grams_left, grams_per_pot, blend, f"Tin-{serial:04d}"))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[1] // row[2]


def secondary(row):
    return row[0]


def limit(n):
    return min(n, 6)
