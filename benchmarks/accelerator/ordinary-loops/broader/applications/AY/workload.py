"""Find the largest stock count for any one product across warehouse bins.

Each count sheet line records a product code, a number of packs and the
number of units per pack. Loose items count as packs of one. The same code
can appear in several bins and in different pack sizes. Return the largest
combined quantity in individual units, or zero for an empty sheet.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    first_code = rng.randint(10000, 65000)
    catalogue = max(1, (n + 2) // 3)
    popular = max(1, catalogue // 10)
    codes = []
    packs = []
    units_per_pack = []
    for _ in range(n):
        # Fast-selling products occupy extra bins near the packing stations.
        selection = popular if rng.randrange(3) == 0 else catalogue
        codes.append(first_code + rng.randrange(selection))
        packs.append(rng.randint(1, 36))
        units_per_pack.append(rng.choice((1, 6, 12, 24)))
    return codes, packs, units_per_pack


def total(codes, packs, units_per_pack):
    stock = {}
    for code, count, size in zip(codes, packs, units_per_pack, strict=True):
        stock[code] = stock.get(code, 0) + count * size
    return max(stock.values(), default=0)


def check(codes, packs, units_per_pack):
    # Check each product against the entire sheet independently.
    quantities = []
    for product in set(codes):
        units = sum(packs[i] * units_per_pack[i]
                    for i, code in enumerate(codes) if code == product)
        quantities.append(units)
    return max(quantities, default=0)
