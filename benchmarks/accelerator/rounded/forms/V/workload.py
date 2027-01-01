"""Tax-free workbook orders for a series of school workshops.

Each workshop needs one book per pupil. The supplier ships whole cartons
to each site, with no sharing of leftovers between sites. Attendance grows
by a fixed number per workshop. The quoted cost per carton goes up by a
fixed number of cents per shipment. Long series extrapolate this schedule.
"""

import random as _random


SOURCE = (
    "sum(((pupils + growth*x + pack - 1)//pack) * (price + rise*x)"
    " for x in range(n))"
)


def generate(seed, n):
    rng = _random.Random(seed)
    pack = rng.choice((12, 18, 24, 30, 48))
    return {
        "n": n,
        "pupils": rng.randint(32, 280),
        "growth": rng.randint(1, 11),
        "pack": pack,
        "price": pack * rng.randint(90, 225),
        "rise": rng.randint(1, 9),
    }


def typed(params):
    # Adding pack-1 converts a ceiling to a floor. With y whole cartons,
    # only the y and x*y coefficients contribute to the total cents.
    d = params["pack"]
    b = params["pupils"] + d - 1
    c = (0, 0, params["price"], 0, params["rise"], 0, 0, 0, 0, 0)
    return params["n"], params["growth"], b, d, c


def direct(params):
    pupils, growth = params["pupils"], params["growth"]
    price, rise, pack = params["price"], params["rise"], params["pack"]
    total = 0
    for _ in range(params["n"]):
        cartons = -(-pupils // pack)
        total += cartons * price
        pupils += growth
        price += rise
    return total
