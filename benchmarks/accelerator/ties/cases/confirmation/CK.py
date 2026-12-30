"""Wholesale offers from a blender specializing in black tea."""

import random


TITLE = "Wholesale tea blend sell sheet"
DESCRIPTION = (
    "Shuffled offers from a black tea specialist sort by tea base, then by cents "
    "per kilogram calculated from the pack count, grams per pack and case price."
)


def make(n, seed):
    rng = random.Random(seed)
    bases = ("Black", "Green", "Herbal", "Oolong", "White")
    flavours = ("Bergamot", "Citrus peel", "Ginger", "Mint", "Peach", "Vanilla")
    quotes = {}
    rows = []
    for i, base in enumerate(rng.choices(bases, weights=(75, 14, 7, 3, 1), k=n)):
        # A supplier sometimes extends the previous case offer to another blend.
        if base not in quotes or rng.randrange(12) != 0:
            packs = rng.choice((6, 12, 24))
            grams = rng.choice((50, 80, 100, 125, 200))
            weight = packs * grams
            cents = rng.randrange(3 * weight, 19 * weight)
            quotes[base] = f"{packs}|{grams}|{cents}"
        rows.append((base, rng.choice(flavours), f"BL-{i + 1:04d}", quotes[base]))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    packs, grams, cents = map(int, row[3].split("|"))
    weight = packs * grams
    return (1000 * cents + weight // 2) // weight


def limit(n):
    return max(1, n // 2)
