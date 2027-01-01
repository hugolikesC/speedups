"""Total handling fees in cents for a stationery shop's daily orders.

The shop orders a fixed number of additional packs each day. Its supplier
charges a picking fee per pack and a surcharge when the merchandise subtotal
falls below a fixed threshold. All prices are in cents. The result excludes
the cost of the stationery itself.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    first_packs = rng.randint(2, 12)
    daily_growth = rng.randint(1, 4)
    pack_price = rng.randrange(125, 501, 5)
    pick_fee = rng.randint(4, 15)
    threshold = rng.choice((5000, 7500, 10000, 12500))
    surcharge = rng.choice((150, 225, 300, 375))
    return n, first_packs, daily_growth, pack_price, pick_fee, threshold, surcharge


def total(days, first_packs, daily_growth, pack_price, pick_fee, threshold, surcharge):
    fees = 0
    packs = first_packs
    for _ in range(days):
        fees += packs * pick_fee
        if packs * pack_price < threshold:
            fees += surcharge
        packs += daily_growth
    return fees


def check(days, first_packs, daily_growth, pack_price, pick_fee, threshold, surcharge):
    # Count all packs in the arithmetic progression. For the surcharge,
    # find the largest whole pack count strictly below the threshold.
    packs = days * first_packs + daily_growth * days * (days - 1) // 2
    last_small = (threshold - 1) // pack_price
    small_orders = max(0, (last_small - first_packs) // daily_growth + 1)
    return packs * pick_fee + min(days, small_orders) * surcharge
