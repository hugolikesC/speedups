"""Sum squared layer thicknesses in square micrometres.

The first layer is 2 to 8 micrometres thick. Each successive layer is
one micrometre thicker. A stack of zero layers contributes zero.
"""

from random import Random


def generate(seed, n):
    return n, Random(seed).randint(2, 8)


def _squares_through(k):
    """Sum the squares of the integers from 1 through k, inclusive."""
    return k * (k + 1) * (2 * k + 1) // 6


def total(n, first):
    """Exclude the thicknesses below the first layer from the cumulative sum."""
    last = first + n - 1
    return _squares_through(last) - _squares_through(first - 1)


def check(n, first):
    return sum(thickness * thickness for thickness in range(first, first + n))
