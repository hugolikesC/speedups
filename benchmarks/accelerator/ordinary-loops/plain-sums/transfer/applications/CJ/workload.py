"""Sum products of global row and column indices across a rectangular tile.

The tile starts at its top-left cell and advances one grid unit per row
and column. Each cell contributes its coordinate product in squared grid
units. An empty tile contributes zero.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    top = rng.randint(10_000_001, 99_999_999)
    left = rng.randint(10_000_001, 99_999_999)
    height = isqrt(n)
    width = (n + height // 2) // height if height else 0
    return top, left, height, width


def total(top, left, height, width):
    # Every row pairs with every column, so the sum factors into two sums.
    rows = height * (2 * top + height - 1) // 2
    columns = width * (2 * left + width - 1) // 2
    return rows * columns


def check(top, left, height, width):
    return sum(row * column
               for row in range(top, top + height)
               for column in range(left, left + width))
