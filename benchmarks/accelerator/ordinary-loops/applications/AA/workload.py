"""Budget for weeding a rectangular community garden, in cents.

The plot grows by a fixed number of feet along each axis between visits.
The contractor bills by the square foot. Once the area exceeds the
agreed limit, a volume discount applies to the whole plot for that visit.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    width = rng.randint(10, 25)
    length = rng.randint(24, 48)
    wider = rng.randint(1, 2)
    longer = rng.randint(1, 3)
    regular = rng.randint(6, 12)
    discounted = regular - rng.randint(1, 3)

    # Set the limit at a planned footprint. The visit at that exact
    # size still uses the regular price.
    margin = max(1, n // 3)
    stage = rng.randint(margin, max(margin, n - margin)) - 1
    limit = (width + stage * wider) * (length + stage * longer)
    return n, width, length, wider, longer, min(limit, 10**15), regular, discounted


def total(visits, width, length, wider, longer, limit, regular, discounted):
    cents = 0
    for visit in range(visits):
        if (width + visit * wider) * (length + visit * longer) > limit:
            cents += discounted * (width + visit * wider) * (length + visit * longer)
        else:
            cents += regular * (width + visit * wider) * (length + visit * longer)
    return cents


def check(visits, width, length, wider, longer, limit, regular, discounted):
    # Each expansion adds a strip along each side and a corner.
    # As the sides grow, the two strips gain one corner area apiece.
    area = width * length
    corner = wider * longer
    added = wider * length + longer * width + corner
    full_price_area = 0
    reduced_price_area = 0
    for visit in range(visits):
        if area <= limit:
            full_price_area += area
        else:
            reduced_price_area += area
        area += added
        added += 2 * corner
    return regular * full_price_area + discounted * reduced_price_area
