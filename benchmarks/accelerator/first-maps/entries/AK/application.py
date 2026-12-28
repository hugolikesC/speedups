"""Loose stock by catalog entry after filling eight-unit cartons."""

from itertools import repeat
from operator import and_


_CARTON = 8
_STOCK_MASK = 0xFFFF


def label():
    return "Loose warehouse stock after packing cartons of eight"


def unique(seed, n):
    """Pack a catalog number above an unsigned 16-bit quantity."""
    cycle, first = divmod(seed, 1_000_000)
    rows = []
    for i in range(n):
        # The stride visits every catalog number before it repeats.
        product = 1 + (first + 7919 * i) % 1_000_000
        units = (17 * product + product // 31 + cycle) % 4096
        rows.append((product << 16) | units)
    return tuple(rows)


def convert(item):
    units = item & _STOCK_MASK
    return units % _CARTON


def fast(items):
    # The three remainder bits lie entirely within the quantity field.
    return tuple(map(and_, items, repeat(_CARTON - 1)))
