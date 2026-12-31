"""Raw cutting area for rectangular segments of a stepped quilt panel."""

from random import Random


def generate(seed, n):
    bits = Random(seed).getrandbits
    height = 30 + 5 * bits(2)
    width = 25 + 5 * bits(2)
    rise = 1 + bits(2)
    run = 2 + bits(2)
    seam = 5 + bits(2)

    allowance = ("*", 2, seam)
    cut_height = ("+", ("+", height, allowance), ("*", rise, ("var", 0)))
    cut_width = ("+", ("+", width, allowance), ("*", run, ("var", 1)))
    return ((n,), (1, 1)), ("*", cut_height, cut_width)


def direct(bounds, expr):
    """Visit each rectangular cut and add its area in square millimetres."""
    _, height, width = expr
    _, first_height, allowance = height[1]
    _, first_width, _ = width[1]
    margin = allowance[1] * allowance[2]
    rise, run = height[2][1], width[2][1]
    total = 0
    for row in range(bounds[0][0]):
        cut_height = first_height + margin + rise * row
        first_area = cut_height * (first_width + margin)
        increment = cut_height * run
        for column in range(row + 1):
            total += first_area + increment * column
    return total
