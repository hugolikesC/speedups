"""Regional paint offers with a choice of paint, tin and roller components."""

from math import isqrt
from random import Random


def generate(seed, n):
    """Return six retail tables, the five equality joins and the district column."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected 1 to 8192 offers")
    rng = Random(seed)
    districts = isqrt(n)
    cards = max(1, n // rng.randrange(5, 10))
    families = max(1, n // rng.randrange(10, 17))
    bases = max(1, isqrt(n) // 2)
    fittings = max(1, isqrt(n) // 3)

    def options(groups, low=1, high=3):
        for key in range(groups):
            for slot in range(rng.randint(min(low, n), min(high, n))):
                yield key, slot

    def credit():
        return rng.choice((0, 1, 1, 1, 1, 1, 1, 2))

    # A card is usually advertised with its recommended family of frames.
    # Negative card IDs represent old offers missing from the active catalogue.
    recommended = tuple(rng.randrange(families) for _ in range(cards))
    offers = []
    for i in range(n):
        card = rng.randrange(cards)
        family = recommended[card] if rng.randrange(4) else rng.randrange(families)
        if i < n // 8:
            card = -1 - card
        placements = rng.choice((-2, -1, -1, 1, 1, 1, 1, 1, 2))
        offers.append((placements, rng.randrange(districts), card, family))
    rng.shuffle(offers)

    # Colour card, shade code, paint base.
    shades = tuple((credit(), card, 4 * card + slot, rng.randrange(bases))
                   for card, slot in options(cards, 2, 4))
    # Frame code, fitting standard, frame family.
    frames = tuple((credit(), 3 * family + slot, rng.randrange(fittings), family)
                   for family, slot in options(families))
    # Tin code, paint base, millilitres.
    tins = tuple((credit(), 3 * base + slot, base, (250, 1000, 2500)[slot])
                 for base, slot in options(bases))
    # Fitting standard, sleeve code, pile length in millimetres.
    sleeves = tuple((credit(), fit, 3 * fit + slot, (5, 10, 18)[slot])
                    for fit, slot in options(fittings))
    # Tray code, capacity in millilitres, fitting standard.
    trays = tuple((credit(), 3 * fit + slot, (250, 500, 1000)[slot], fit)
                  for fit, slot in options(fittings))

    tables = (tuple(offers), shades, frames, tins, sleeves, trays)
    edges = ((0, 2, 1), (0, 3, 3), (1, 3, 2), (2, 2, 1), (2, 2, 3))
    return tables, edges, 1
