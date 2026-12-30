"""Loading order for a theatre scenery depot."""

import random


TITLE = "Stage scenery loading by wave and cart"
DESCRIPTION = (
    "Shuffled scenery tags sort by loading wave and then cart number, with most "
    "pieces in the main wave and scan order preserved for pieces sharing a cart."
)


def make(n, seed):
    rng = random.Random(seed)
    # Early setup, main scenery, finishing pieces and late additions.
    waves = rng.choices((1, 2, 3, 4), weights=(7, 80, 11, 2), k=n)
    cart = [0] * 5
    rows = []
    for tag, wave in enumerate(waves, 1):
        # An occasional piece fits on the current cart for this wave.
        if not cart[wave] or rng.randrange(10):
            cart[wave] += 1
        piece = rng.choice(("flat", "rail", "trim panel", "fascia", "column"))
        rows.append((wave, cart[wave], tag, piece))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return None
