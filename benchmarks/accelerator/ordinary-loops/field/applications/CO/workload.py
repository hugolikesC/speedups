"""Count house lots left after setting aside parks in a triangular subdivision.

A plan with s rows has s lots in the first row, then s - 1, down to one.
Rows and columns start at one. Diagonal d consists of the d lots whose row
and column add to d + 1. On one chosen diagonal, the planner reserves a park
in the first designated row and every few rows thereafter. Each park takes
one lot. All other lots are available for houses.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    # The midpoint between consecutive triangular areas is side**2 / 2.
    # Choose the closest complete subdivision to n lots, rounding ties up.
    side = isqrt(2 * n)
    diagonal = rng.randint(1, side) if side else 0
    spacing = rng.randint(3, 7)
    first_park = rng.randint(1, spacing)
    return side, diagonal, first_park, spacing


def total(side, diagonal, first_park, spacing):
    lots = side * (side + 1) // 2
    # The selected diagonal crosses rows 1 through diagonal exactly once.
    parks = len(range(first_park, diagonal + 1, spacing))
    return lots - parks


def check(side, diagonal, first_park, spacing):
    houses = 0
    for row in range(1, side + 1):
        width = side + 1 - row
        for column in range(1, width + 1):
            if row + column == diagonal + 1 and row >= first_park:
                if (row - first_park) % spacing == 0:
                    continue
            houses += 1
    return houses
