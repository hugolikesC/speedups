"""Assign each product unit to the shelf slot occupied by its carton."""

from functools import cache
from itertools import repeat
from operator import floordiv


def label():
    return "Packing line carton shelf labels"


def unique(seed, n):
    # A scanner sees every stride-th unit from a run split among lanes.
    start = (997 * seed) % (1 << 30)
    stride = 1 + seed % 8
    return tuple(range(start, start + stride * n, stride))


def convert(item):
    carton = item // 6
    rack, position = divmod(carton, 48)
    level, offset = divmod(position, 12)
    slot = 12 - offset if level % 2 else offset + 1
    return f"R{rack + 1:03d}-{'ABCD'[level]}{slot:02d}"


def fast(items):
    if len(items) <= 6:
        return tuple(map(convert, items))

    prefixes = {}
    suffixes = [None] * 48

    @cache
    def destination(carton):
        rack, position = divmod(carton, 48)
        prefix = prefixes.get(rack)
        if prefix is None:
            prefix = prefixes[rack] = "R" + str(rack + 1).zfill(3)
        suffix = suffixes[position]
        if suffix is None:
            level, offset = divmod(position, 12)
            slot = 12 - offset if level & 1 else offset + 1
            suffix = "-" + "ABCD"[level] + str(slot).zfill(2)
            suffixes[position] = suffix
        return prefix + suffix

    cartons = map(floordiv, items, repeat(6))
    return tuple(map(destination, cartons))
