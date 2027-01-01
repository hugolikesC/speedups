"""Estimate weekly greenhouse bench rent as a crop canopy spreads.

The nursery measures a rectangular footprint at the end of each week.
Width and length grow by fixed centimetres per day. A footprint reaching
the target in square centimetres needs a wider aisle and incurs a premium.
Both weekly rates are cents per square decimetre, so the total is in
hundredths of a cent before invoice rounding.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    width = rng.randint(20, 40)
    length = rng.randint(50, 90)
    widen = rng.randint(1, 2)
    extend = rng.randint(1, 3)
    rent = rng.randint(2, 5)
    premium = rng.randint(1, 3)
    # A typical move to the wider aisle occurs in the middle of the lease.
    days = 7 * n
    move_day = rng.randint((days + 2) // 3, (2 * days) // 3)
    target = (width + move_day * widen) * (length + move_day * extend)
    return n, width, length, widen, extend, target, rent, premium


def total(n, width, length, widen, extend, target, rent, premium):
    bill = 0
    for week in range(n):
        span = width + 7 * (week + 1) * widen
        depth = length + 7 * (week + 1) * extend
        if span * depth >= target:
            bill += span * depth * (rent + premium)
        else:
            bill += span * depth * rent
    return bill


def check(n, width, length, widen, extend, target, rent, premium):
    # Each week's new area is two edge strips plus their shared corner.
    across = 7 * widen
    along = 7 * extend
    corner = across * along
    area = width * length
    gain = length * across + width * along + corner
    rented_area = 0
    wide_aisle_area = 0
    for _ in range(n):
        area += gain
        gain += 2 * corner
        rented_area += area
        if area >= target:
            wide_aisle_area += area
    return rent * rented_area + premium * wide_aisle_area
