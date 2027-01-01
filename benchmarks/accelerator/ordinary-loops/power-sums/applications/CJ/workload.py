"""Measure the raw mixed moment of a rectangular calibration image.

Each lit pixel contributes one count. Pixel centres have signed integer
coordinates relative to a fixed optical origin. The (6, 6) moment weights
each count by the sixth power of each coordinate, giving a total in
counts times pixel spacing to the twelfth power. Pixels on either axis
contribute zero, as does an empty rectangle.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    width = isqrt(n)
    height = (n + width // 2) // width if width else 0
    left = rng.randint(-12, 12)
    top = rng.randint(-12, 12)
    return left, left + width, top, top + height


def total(left, right, top, bottom):
    moment = 0
    for x in range(left, right):
        for y in range(top, bottom):
            moment += (x**3)**2 * (y**3)**2
    return moment


def _prefix(stop):
    # This sixth-power sum has F(0) = 0 and F(k+1) - F(k) = k**6.
    # The difference identity holds on both sides of the optical origin.
    pair = stop * (stop - 1)
    return pair * (2 * stop - 1) * (3 * pair * pair - 3 * pair + 1) // 42


def check(left, right, top, bottom):
    # Every column meets every row, so the two axis sums multiply.
    columns = _prefix(right) - _prefix(left)
    rows = _prefix(bottom) - _prefix(top)
    return columns * rows
