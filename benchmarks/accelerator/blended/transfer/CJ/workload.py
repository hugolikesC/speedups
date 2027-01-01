"""Measure banner alignment corrections in a synthetic planning diagram.

The banner baselines follow a descending guide. The layout engine rounds
their signed offsets down to whole pixels, with positive values above the
reference line. A caption margin gives more latitude below the line than
above it. Move each baseline only as far as the nearest permitted row.

The result is the sum of the areas swept by the horizontal baselines in
square pixels. Two section titles use wider banners. Some diagrams also
have a cover banner. Long runs extend the guide beyond the visible page.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    grid = rng.choice((8, 12, 16))
    start = rng.randrange(28 * grid, 53 * grid)
    fall = rng.randint(grid // 4, grid - 1)

    # The two roots identify title positions. Intervening banners are ordinary.
    first = rng.randint(3, 8)
    second = first + rng.randint(6, 15)
    normal = rng.randint(36, 64)
    title = normal + rng.randint(18, 36)
    width = ("if", "x", "==", 1, -(first + second), first * second, title, normal)
    if rng.randrange(2):
        width = ("if", "x", "==", 0, 1, 0, title + 24, width)

    top = rng.randint(2, 6)
    bottom = -top - rng.randint(1, 4)
    lift = ("if", "y", "<", 0, 1, -bottom, ("-", bottom, "y"), 0)
    shift = ("if", "y", ">", 0, 1, -top, ("-", "y", top), lift)
    return n, -fall, start, grid, ("*", width, shift)


def direct(n, a, b, d, expr):
    _, width, shift = expr
    cover = None
    if width[3] == 0:
        cover, width = width[6], width[7]
    root_sum = -width[4]
    gap = isqrt(root_sum * root_sum - 4 * width[5])
    first = (root_sum - gap) // 2
    second = first + gap
    title, normal = width[6], width[7]
    top, bottom = -shift[5], -shift[7][5]

    area = 0
    for column in range(n):
        row = (b + a * column) // d
        aligned = min(top, max(bottom, row))
        if column == 0 and cover is not None:
            pixels = cover
        elif column == first or column == second:
            pixels = title
        else:
            pixels = normal
        area += pixels * abs(row - aligned)
    return area
