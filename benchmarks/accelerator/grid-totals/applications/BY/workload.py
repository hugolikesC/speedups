"""Audit walks for a touring theatre's prop storage plans.

A plan has x wide low cases followed by y narrow upright cases along one
aisle. Each case holds one kit. The show needs a minimum number of slots,
including room for spares. The cases share a floor allowance in the shop
and a freight volume allowance on tour. Dimensions are in decimetres.
The volume budget ignores packing gaps in this synthetic model.

For each feasible plan the clerk checks each slot on a separate round trip
from the desk to the centre of its front. Sum the walking distances over
the candidate plans, counting each pair of quantities once.
"""

from random import Random


def generate(seed, width, height):
    """Choose stock dimensions and budgets based on forecast stock usage."""
    rng = Random(seed)
    wide = rng.randint(11, 14)
    narrow = rng.randint(6, 8)
    depth = rng.randint(8, 10)
    low_area = wide * depth
    tall_area = narrow * depth
    low_volume = low_area * rng.randint(4, 6)
    tall_volume = tall_area * rng.randint(17, 21)

    # The grid includes choosing none of a type. Reserve capacity for
    # forecast percentages of the two stocks, rounded down in dm² and dm³.
    low_stock = max(0, width - 1)
    tall_stock = max(0, height - 1)
    low = low_stock * rng.randint(48, 69)
    tall = tall_stock * rng.randint(48, 69)
    floor = (low * low_area + tall * tall_area) // 100
    freight = (low * low_volume + tall * tall_volume) // 100
    required = (low_stock + tall_stock) * rng.randint(17, 29) // 100
    rules = ((low_area, tall_area, floor),
             (low_volume, tall_volume, freight),
             (-1, -1, -required))

    # Within each group the round trips add odd multiples of its case
    # width. Each upright visit also traverses all x low cases twice.
    approach = 2 * rng.randint(6, 28)
    c = (0, approach, approach, wide, 2*wide, narrow, 0, 0, 0, 0)
    return width, height, rules, c


def direct(width, height, rules, c):
    """Check the possible quantities and add each feasible plan's distance."""
    if not width or not height:
        return 0
    (low_area, tall_area, floor), (low_volume, tall_volume, freight), slots = rules
    required = -slots[2]
    approach, wide, narrow = c[1], c[3], c[5]
    total = 0
    for x in range(width):
        by_floor = (floor - low_area*x) // tall_area
        by_freight = (freight - low_volume*x) // tall_volume
        last = min(by_floor, by_freight)
        if last < 0:
            break
        first = required - x
        if first > last or first >= height:
            continue
        low_walk = x * (approach + wide*x)
        tall_approach = approach + 2*wide*x
        for y in range(height):
            if y > last:
                break
            if y >= first:
                total += low_walk + y * (tall_approach + narrow*y)
    return total
