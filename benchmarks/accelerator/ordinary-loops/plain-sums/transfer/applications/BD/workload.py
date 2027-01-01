"""Sum squared distances from grid cell centres to a survey mark.

The rectangular plot has one-metre square cells. The first cell centre
is (0, 0), and the mark has integer coordinates in metres on the same
axes. The result is in square metres. An empty plot contributes zero.
"""

import random
from math import isqrt


def generate(seed, n):
    """Cover at least n cells in full rows and allow marks just off the plot."""
    rng = random.Random(seed)
    height = isqrt(n)
    width = (n + height - 1) // height if height else 0
    return width, height, rng.randint(-1, width), rng.randint(-1, height)


def _axis_sum(length, mark):
    """Sum (i - mark) squared for i from zero through length minus one."""
    positions = length * (length - 1) // 2
    squares = length * (length - 1) * (2 * length - 1) // 6
    return squares - 2 * mark * positions + length * mark**2


def total(width, height, mark_x, mark_y):
    # Each horizontal distance occurs in every row, each vertical one
    # in every column. Only two one-dimensional sums are needed.
    return height * _axis_sum(width, mark_x) + width * _axis_sum(height, mark_y)


def check(width, height, mark_x, mark_y):
    return sum(
        (x - mark_x)**2 + (y - mark_y)**2
        for y in range(height)
        for x in range(width)
    )
