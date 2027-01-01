"""Quote the ink for a rectangular tile of a large raster gradient.

A fully covered pixel costs one ink credit. The price starts at a base
level and rises by a few trillionths of a credit per column and per row.
Global pixel coordinates keep the gradient continuous across tile edges.
Return the unrounded charge in trillionths of a credit. The right and
bottom coordinates are excluded, and an empty tile costs zero.
"""
from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    height = isqrt(n)
    width = (n + height - 1) // height if height else 0
    left = rng.randint(10**8, 10**11)
    top = rng.randint(10**8, 10**11)
    # Even at the far corner, the price stays below one full credit.
    base = rng.randint(1, 50) * 10**9
    across = rng.randint(1, 4)
    down = rng.randint(1, 4)
    return left, left + width, top, top + height, base, across, down


def total(left, right, top, bottom, base, across, down):
    cost = 0
    for y in range(top, bottom):
        for x in range(left, right):
            cost += base + across * x + down * y
    return cost


def check(left, right, top, bottom, base, across, down):
    # Opposite pixels always sum to the same price as the two corner pixels.
    # Pairing every pixel counts each one twice, even a central pixel.
    pixels = (right - left) * (bottom - top)
    first = base + across * left + down * top
    last = base + across * (right - 1) + down * (bottom - 1)
    return pixels * (first + last) // 2
