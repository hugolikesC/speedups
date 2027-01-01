"""Forecast hotel charges in whole dollars for a season of one-night tours.

The operator starts with small groups and adds one guest after each run
of equally sized tours. A partly filled room still costs the full rate.
Peak dates include both endpoints. Large blocks earn a discount per paid
room and some hotels waive the charge for one room at a higher threshold.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    guests = rng.randint(10, 17)
    beds = rng.choice((2, 3))
    runs = rng.randint(28, 44)
    span = max(1, (n + runs - 1) // runs)
    # Tour x has guests + floor(x/span) people. Adding beds - 1 before
    # division rounds up. The nested integer divisions combine exactly.
    b = (guests + beds - 1) * span
    d = beds * span

    first = n * rng.randint(20, 35) // 100
    last = n * rng.randint(58, 76) // 100
    regular = rng.randint(85, 160)
    peak = regular + rng.randint(20, 50)
    # The product (x - first)*(x - last) is nonpositive on the peak dates.
    rate = ("if", "x", "<=", 1, -first - last, first * last, peak, regular)

    opening = (guests + beds - 1) // beds
    bulk = opening + rng.randint(2, 4)
    rebate = ("if", "y", ">=", 0, 1, -bulk, rng.randint(4, 12), 0)
    charged = "y"
    if rng.randrange(2):
        waiver = bulk + rng.randint(2, 4)
        charged = ("if", "y", ">=", 0, 1, -waiver, ("-", "y", 1), "y")

    return n, 1, b, d, ("*", charged, ("-", rate, rebate))


def direct(n, a, b, d, expr):
    """Quote each block separately, applying eligibility before any waiver."""
    _, charged, pricing = expr
    _, dates, discount = pricing
    combined = -dates[4]
    width = isqrt(combined * combined - 4 * dates[5])
    first, last = (combined - width) // 2, (combined + width) // 2
    peak, regular = dates[6], dates[7]
    bulk, rebate = -discount[5], discount[6]
    waiver = None if charged == "y" else -charged[5]

    total = 0
    for x in range(n):
        rooms = (a*x + b) // d
        price = peak if first <= x <= last else regular
        if rooms >= bulk:
            price -= rebate
        if waiver is not None and rooms >= waiver:
            rooms -= 1
        total += rooms * price
    return total
