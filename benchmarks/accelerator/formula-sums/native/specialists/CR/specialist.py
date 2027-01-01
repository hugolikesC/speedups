"""Count showroom placements by summing over the two edges of each strip.

Fix the number of wide racks. Adding one narrow rack increases capacity t
by d slots. With z = 2*t + d - 1, the cubic F(t) = z*(z*z - d*d - 3)
satisfies F(t) - F(t-d) = 24*d*t*(t-1). Thus the strip needs only F at
the largest allowed capacity and at the capacity just below the first
allowed one. The short periods below rely on the small positive rack
areas and slot counts. The cubic is specific to two distinct products.
"""

from math import gcd


def _series(first, step, count, d):
    """Sum F over equally spaced capacities using the mean of z."""
    center = 2 * first + d - 1 + (count - 1) * step
    # Odd centered moments vanish. Three times the variance of z
    # is step squared times (count squared minus one).
    spread = step * step * (count * count - 1)
    return count * center * (center * center + spread - d * d - 3)


def _edge(lo, stop, budget, cost, unit, sw, sn):
    """The narrow count at wide count w is (budget - cost*w) // unit."""
    if lo >= stop:
        return 0
    divisor = gcd(cost, unit)
    period = unit // divisor
    # Advancing by one period removes exactly cost // divisor narrow racks.
    step = sw * period - sn * (cost // divisor)
    result = 0
    for w in range(lo, min(stop, lo + period)):
        first = sw * w + sn * ((budget - cost * w) // unit)
        count = 1 + (stop - 1 - w) // period
        result += _series(first, step, count, sn)
    return result


def total(params):
    n, h = params["n"], params["h"]
    if not n or not h:
        return 0
    an, aw = params["an"], params["aw"]
    sn, sw = params["sn"], params["sw"]
    floor, stock = params["floor"], params["stock"]

    # Intersect the real lower and upper bounds on narrow racks with
    # [1, n]. If a nonempty real interval contains no integer, its upper
    # floor equals the lower ceiling minus one, so the two F values cancel.
    lo = max(1, (stock - 1 - sn * n) // sw + 1)
    stop = min(h, (floor - an) // aw) + 1
    slope = sn * aw - an * sw
    margin = sn * floor - an * stock
    if slope > 0:
        stop = min(stop, margin // slope + 1)
    elif slope < 0:
        lo = max(lo, -(margin // -slope))
    elif margin < 0:
        return 0
    if lo >= stop:
        return 0

    # The floor permits all n narrow racks up to the first split.
    split = min(stop, max(lo, (floor - an * n) // aw + 1))
    upper = _series(sw * lo + sn * n, sw, split - lo, sn)
    upper += _edge(split, stop, floor, aw, an, sw, sn)

    # Only capacities up through stock minus one are rejected. Once a
    # single narrow rack suffices, the lower edge uses zero narrow racks.
    split = min(stop, max(lo, (stock - 1 - sn) // sw + 1))
    lower = _edge(lo, split, stock - 1, sw, sn, sw, sn)
    lower += _series(sw * split, sw, stop - split, sn)
    return (upper - lower) // (24 * sn)
