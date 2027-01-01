"""Calculate a community garden's irrigation allowance in litres.

The water cooperative repeats a 52-week calendar. Week zero restores the
full allowance. After the last full week, a lower cap applies to each
watering turn until renewal. One millimetre over one square metre is one
litre. The garden plans from near a seasonal change, with negative offsets
denoting weeks before renewal.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    interval = rng.choice((1, 2))
    last_full = rng.randint(20, 24)
    first_week = rng.choice((-1, last_full)) - rng.randint(0, 6)
    area_m2 = rng.randint(20, 180)
    full_mm = rng.randint(14, 24)
    dry_mm = rng.randint(5, 10)
    return n, interval, first_week, last_full, area_m2, full_mm, dry_mm


def total(n, interval, first_week, last_full, area_m2, full_mm, dry_mm):
    total = 0
    for i in range(n):
        if (interval * i + first_week) % 52 > last_full:
            total += area_m2 * dry_mm
        else:
            total += area_m2 * full_mm
    return total


def check(n, interval, first_week, last_full, area_m2, full_mm, dry_mm):
    # Walk the printed weekly calendar and convert the accumulated depth once.
    full_weeks = last_full + 1
    calendar = [full_mm] * full_weeks + [dry_mm] * (52 - full_weeks)
    week = first_week
    if week < 0:
        week += 52
    depth = 0
    for _ in range(n):
        depth += calendar[week]
        week += interval
        if week >= 52:
            week -= 52
    return area_m2 * depth
