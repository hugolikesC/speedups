"""Translate box serial numbers to shelf codes on a packing line."""

from itertools import repeat
from operator import rshift


def label():
    return "Shelf codes for numbered packing boxes"


def unique(seed, n):
    # A run can start partway through a shelf at a 900-box lot boundary.
    first = 900 * seed
    return tuple(range(first, first + n))


def convert(item):
    return item // 32


def fast(items):
    n = len(items)
    if n < 2:
        return (items[0] >> 5,) if n else ()

    first = items[0]
    if first == items[-1] and items.count(first) == n:
        return (first >> 5,) * n

    return tuple(map(rshift, items, repeat(5)))
