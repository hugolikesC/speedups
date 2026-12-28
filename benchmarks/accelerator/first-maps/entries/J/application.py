"""Locate catalogue records in pages containing 256 entries each."""

from itertools import repeat
from operator import rshift


def label():
    return "Digital library catalogue pages for record IDs"


def unique(seed, n):
    """Interleave consecutive record IDs from eight catalogue collections."""
    start = (seed * 10_001) % 10_000_000_000
    return tuple((i % 8) * 100_000_000_000 + start + i // 8 for i in range(n))


def convert(item):
    return item // 256


def fast(items):
    n = len(items)
    if not n:
        return ()
    if n == 1:
        return (items[0] >> 8,)
    if n >= 32:
        page = items[0] >> 8
        if items[-1] >> 8 == page and items[n // 2] >> 8 == page:
            # Endpoints alone cannot establish that every ID shares a page.
            if min(items) >> 8 == page and max(items) >> 8 == page:
                return (page,) * n
    return tuple(map(rshift, items, repeat(8)))
