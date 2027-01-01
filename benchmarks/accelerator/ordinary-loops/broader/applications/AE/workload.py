"""Count stationery kits that fit a fixed budget, with all prices in cents.

Each kit is an ordered pair of inventory entries, one notebook followed by
one pen set. Different entries at the same price count separately. A kit
that costs exactly the budget qualifies.
"""

from bisect import bisect_right
from random import Random


def generate(seed, n):
    """Stock each list with n items priced in quarter-dollar increments."""
    rng = Random(seed)
    notebooks = [25 * rng.randint(16, 88) for _ in range(n)]
    pen_sets = [25 * rng.randint(8, 64) for _ in range(n)]
    return notebooks, pen_sets, 2500


def total(notebooks, pen_sets, budget):
    prices = sorted(pen_sets)
    return sum(bisect_right(prices, budget - price) for price in notebooks)


def check(notebooks, pen_sets, budget):
    count = 0
    for notebook in notebooks:
        for pens in pen_sets:
            if notebook + pens <= budget:
                count += 1
    return count
