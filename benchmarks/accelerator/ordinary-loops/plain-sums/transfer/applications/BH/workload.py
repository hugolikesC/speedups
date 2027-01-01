"""Count products that reach a volume discount across a purchase history.

Each entry is a product number and a positive quantity in units. Purchases
of the same product can be separated by other entries. A product qualifies
once its combined quantity reaches the limit, set to one dozen units in
the examples. Each qualifying product counts once, even for several dozen.
"""

from itertools import groupby
from random import Random


def generate(seed, n):
    rng = Random(seed)
    catalogue = max(8, n // 6)
    bestsellers = max(2, catalogue // 10)
    quantities = (1, 1, 1, 2, 2, 3, 4, 6, 12)
    entries = []
    for _ in range(n):
        # A third of the purchases come from a smaller set of popular items.
        pool = bestsellers if rng.randrange(3) == 0 else catalogue
        entries.append([rng.randint(1, pool), rng.choice(quantities)])
    return entries, 12


def total(entries, limit):
    units = {}
    for product, quantity in entries:
        units[product] = units.get(product, 0) + quantity
    return sum(quantity >= limit for quantity in units.values())


def check(entries, limit):
    """Bring each product's purchases together and count qualifying groups."""
    count = 0
    for _, purchases in groupby(sorted(entries), key=lambda row: row[0]):
        if sum(row[1] for row in purchases) >= limit:
            count += 1
    return count
