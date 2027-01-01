"""Total cents across a price list for one through n mounting bracket kits.

Each quantity is quoted as a separate cutting run. A kit needs several steel
blanks. The shop cuts extra test blanks once per run and bills whole sheets,
with no offcuts carried between quotes. At a minimum kit quantity the shop
uses a cutting fixture and charges less per blank, including the test cuts.
The supplier discounts every sheet in a bundle-sized order. Some suppliers
offer a second price break at two bundles.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    per_kit = rng.randint(3, 6)
    tests = rng.randint(1, 2)
    # Rows and columns of usable blanks after edge trim.
    capacity = rng.randint(4, 5) * rng.randint(6, 7)
    # At index x the order is for x + 1 kits. Round its sheet count up.
    offset = per_kit + tests + capacity - 1

    fixture_min = rng.choice((12, 16, 20, 24))
    hand = rng.randint(18, 36)
    fixture = hand - rng.randint(3, 7)
    cut_rate = ("if", "x", ">=", 0, 1, 1 - fixture_min, fixture, hand)
    blanks = ("+", ("*", per_kit, "x"), per_kit + tests)

    bundle = rng.choice((8, 10, 12))
    single = rng.randrange(3000, 6501, 50)
    bulk = single - rng.randrange(100, 251, 25)
    discounted = bulk
    if rng.randrange(2):
        double = bulk - rng.randrange(50, 151, 25)
        discounted = ("if", "y", ">=", 0, 1, -2 * bundle, double, bulk)
    sheet_rate = ("if", "y", ">=", 0, 1, -bundle, discounted, single)

    quote = ("+", ("*", blanks, cut_rate), ("*", "y", sheet_rate))
    return n, per_kit, offset, capacity, quote


def direct(n, a, b, d, expr):
    """Compute each order from its blank count and the shop's price tiers."""
    tests = b - a - (d - 1)
    cut_rate = expr[1][2]
    fixture_min = 1 - cut_rate[5]
    fixture, hand = cut_rate[6:]
    sheet_rate = expr[2][2]
    bundle = -sheet_rate[5]
    discounted, single = sheet_rate[6:]
    if isinstance(discounted, tuple):
        double_min = -discounted[5]
        double, bulk = discounted[6:]
    else:
        double_min = None
        bulk = discounted

    total = 0
    for x in range(n):
        kits = x + 1
        blanks = kits * a + tests
        sheets = (blanks + d - 1) // d
        cutting = fixture if kits >= fixture_min else hand
        if sheets < bundle:
            price = single
        elif double_min is not None and sheets >= double_min:
            price = double
        else:
            price = bulk
        total += blanks * cutting + sheets * price
    return total
