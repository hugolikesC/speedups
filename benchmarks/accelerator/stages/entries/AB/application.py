"""Assign shipping volume bands from product volumes and a fixed packing insert."""

import itertools
import operator


def label():
    return "Shipping volume bands with a packing insert"


def make(seed, n, k):
    """Return distinct product volumes in cubic millimetres."""
    if not n:
        return ()
    base, phase = divmod(seed - 1, 10_000)
    # Each residue selects a centilitre interval. The final offset is in
    # the range 1 to 10,000, including the interval's right endpoint.
    return tuple(
        (100 + base + (phase + 137 * (i % k)) % 10_000) * 10_000
        + 1 + (phase + 433 * i) % 10_000
        for i in range(n)
    )


def prepare(item):
    """Round the catalogue volume up to whole centilitres."""
    return (item + 9_999) // 10_000


def finish(value):
    """Add a 25 cL insert and count started 50 cL shipping bands."""
    return (value + (25 + 49)) // 50


def fast(items):
    # The insert and every band boundary are whole centilitres. Round once
    # in cubic millimetres. Add 250,000 for the insert and 499,999 to round up.
    adjusted = map(operator.add, items, itertools.repeat(749_999))
    return tuple(map(operator.floordiv, adjusted, itertools.repeat(500_000)))
