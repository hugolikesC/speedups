"""Packing stationery prizes from two sizes of stock case.

Compact cases contain several pen packs, a notebook and two sticker sheets.
Family cases contain one pen pack, several notebooks and one sticker sheet.
A prize takes one pen pack, one notebook and optionally one sticker sheet.
Items have individual labels. Count the possible prizes for each acceptable
stock pull, then add those counts across all pulls.

The event forecast sets windows on case count, surplus of compact over
family cases, the three item totals and packed volume in cubic millimetres.
Surplus tracks unmatched cases when the two kinds are displayed in pairs.
Each window combines independent tolerances on the two stocks by root sum
of squares. This is a synthetic planning convention.
"""

from math import isqrt
from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    pens = rng.randint(4, 6)
    books = rng.randint(4, 6)
    # The compact case has three odd dimensions, so the volume ratio
    # retains the entire denominator of the 256 mm cube.
    compact = rng.randrange(215, 230, 2) * 211 * 205
    family = 256**3

    sx, sy = max(0, width-1), max(0, height-1)
    cx = (sx*rng.randint(42, 58)+50)//100
    cy = (sy*rng.randint(42, 58)+50)//100
    percent = rng.randint(24, 31)
    dx, dy = sx*percent, sy*percent

    # On a square with maximum stock m, all lattice points within
    # radius R = m*percent/100 of the forecast pass. Count and surplus
    # bound the pull to a diamond of radius sqrt(2)*R in Manhattan distance.
    # For m >= 127, moving floor(1.1*R) along either axis in either
    # direction violates just the corresponding pen or notebook limit.
    # Opposite shifts of floor(R) cases violate only a surplus limit.
    rules = []
    for u, v in ((1, 1), (1, -1), (pens, 1), (1, books), (2, 1),
                 (compact, family)):
        target = u*cx + v*cy
        slack = isqrt((u*dx)**2 + (v*dy)**2)//100
        rules.append((u, v, target+slack))
        rules.append((-u, -v, slack-target))

    # (pens*x + y) * (x + books*y) * (1 + 2*x + y)
    mixed = pens*books + 1
    c = (0, 0, 0, pens, mixed, books, 2*pens, pens+2*mixed,
         mixed+2*books, books)
    return width, height, tuple(rules), c


def direct(width, height, rules, c):
    """Visit candidate pulls and count their labeled prizes directly."""
    if not width or not height:
        return 0
    min_cases, max_cases = -rules[1][2], rules[0][2]
    min_surplus, max_surplus = -rules[3][2], rules[2][2]
    min_pens, max_pens = -rules[5][2], rules[4][2]
    min_books, max_books = -rules[7][2], rules[6][2]
    min_sheets, max_sheets = -rules[9][2], rules[8][2]
    compact, family, max_volume = rules[10]
    min_volume = -rules[11][2]
    pens, books = c[3], c[5]
    total = 0
    for x in range(width):
        base_pens, base_sheets = pens*x, 2*x
        # Each family case changes these four totals by exactly one.
        first = max(0, min_cases-x, x-max_surplus, min_pens-base_pens,
                    min_sheets-base_sheets)
        last = min(height-1, max_cases-x, x-min_surplus, max_pens-base_pens,
                   max_sheets-base_sheets)
        if first > last:
            continue
        base_volume = compact*x
        for y in range(height):
            if y < first:
                continue
            if y > last:
                break
            notebooks = x + books*y
            volume = base_volume + family*y
            if notebooks > max_books or volume > max_volume:
                break
            if notebooks >= min_books and volume >= min_volume:
                total += (base_pens+y)*notebooks*(1+base_sheets+y)
    return total
