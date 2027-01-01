"""Estimate the total buffer size in bytes for a sequence of square images.

Each uncompressed image uses one byte per pixel, with no headers or row
padding. Side lengths start at first_side pixels and grow by one pixel per
image. All n images are held at once.
"""

import random


def generate(seed, n):
    first_side = random.Random(seed).randint(1_000_000, 3_000_000)
    return first_side, n


def _sum_of_squares(k):
    """Return the sum of the first k positive integer squares."""
    return k * (k + 1) * (2 * k + 1) // 6


def total(first_side, n):
    """Count the bytes for n consecutive sizes without allocating any buffers."""
    last_side = first_side + n - 1
    return _sum_of_squares(last_side) - _sum_of_squares(first_side - 1)


def check(first_side, n):
    return sum(side * side for side in range(first_side, first_side + n))
