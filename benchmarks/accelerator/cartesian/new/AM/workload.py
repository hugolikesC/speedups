"""Weighted squared deviations of finished parcel pallets from loading presets."""

from random import Random


def _lot(rng):
    # Caliper readings in millimetres for cartons with a common footprint.
    free = 230 + rng.randint(-4, 4) + rng.randint(-2, 2)
    if rng.randrange(4) == 0:
        # More compressible cartons travel with heavier interlayer sheets.
        compression = rng.randint(3, 5)
        sheet = rng.choice((2, 3))
    else:
        compression = rng.randint(1, 3)
        sheet = rng.choice((1, 2, 2))
    planned_loads = rng.randint(1, 12)
    return free, free - compression, sheet, planned_loads


def _setup(rng):
    tiers = rng.choice((4, 5, 5, 6, 6, 7))
    nominal_deck = rng.choice((130, 144, 144, 150))
    nominal_cap = rng.choice((4, 6, 10))
    # The wrapper uses a nominal tier pitch and nominal pallet dimensions.
    target = nominal_deck + 230 * tiers + nominal_cap
    deck = nominal_deck + rng.randint(-3, 3)
    cap = nominal_cap + rng.randint(-1, 1)
    return tiers, deck, cap, target


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected 1 to 8192 records per table")
    rng = Random(seed)
    lots = tuple(_lot(rng) for _ in range(n))
    setups = tuple(_setup(rng) for _ in range(n))

    free, settled, sheet, loads = (("col", 0, k) for k in range(4))
    tiers, deck, cap, target = (("col", 1, k) for k in range(4))
    lower = ("*", ("-", tiers, 1), ("+", settled, sheet))
    height = ("+", ("+", deck, cap), ("+", lower, free))
    error = ("-", height, target)
    return (lots, setups), ("*", loads, ("*", error, error))
