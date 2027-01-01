"""Total the handling fees for a print shop's weekly paper orders.

The shop buys a fixed number of extra packs each week. Each pack has a
positive price and a separate handling charge. The supplier adds one flat
surcharge if the paper alone costs less than the order minimum. All prices
and fees are in cents. The result includes only handling and surcharges.

At 500 cents per pack, orders of 8, 10 and 12 packs reach the 5,000-cent
minimum in week two. The shop pays 15 cents per pack for handling and
the 250-cent surcharge only in week one.

>>> total(3, 8, 2, 500, 15, 5000, 250)
700
>>> total(1, 10, 2, 500, 15, 5000, 250)
150
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    first_packs = rng.randint(4, 20)
    growth = rng.randint(1, 4)
    unit_price = rng.choice((125, 150, 200, 250, 300, 375, 400, 500))
    handling = rng.randint(6, 35)
    minimum = rng.choice((5000, 7500, 10000, 12500, 15000))
    surcharge = rng.randrange(250, 801, 50)
    return n, first_packs, growth, unit_price, handling, minimum, surcharge


def total(weeks, first_packs, growth, unit_price, handling, minimum, surcharge):
    fees = 0
    packs = first_packs
    for _ in range(weeks):
        fees += packs * handling
        if packs * unit_price < minimum:
            fees += surcharge
        packs += growth
    return fees


def check(weeks, first_packs, growth, unit_price, handling, minimum, surcharge):
    if weeks <= 0:
        return 0
    # Sum the arithmetic progression of weekly pack counts.
    all_packs = weeks * first_packs + growth * weeks * (weeks - 1) // 2

    # Count weekly increases needed to reach the minimum, rounding up.
    gap = minimum - first_packs * unit_price
    rise = growth * unit_price
    small_orders = min(weeks, max(0, (gap + rise - 1) // rise))
    return all_packs * handling + small_orders * surcharge
