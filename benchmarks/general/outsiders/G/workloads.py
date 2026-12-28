"""Build occupancy histories and answer batches of requests for their counts."""

from itertools import accumulate, islice, starmap
from operator import xor
from random import Random
from struct import Struct


def label():
    return (
        "Parcel lockers, rolling seven-day occupancy charts for a four-week history",
        "Parcel lockers, short before-and-after checks in audit order",
    )


def cases(seed):
    draw = Random(seed).random

    # One bit per compartment. A move toggles an occupied or an empty locker.
    opening = sum(1 << i for i in range(144) if draw() < 0.5)
    moves = tuple(1 << i for i in range(144))
    busy = moves + (0,) * 48
    quiet = moves + (0,) * 432
    # Quarter hours from midnight. Higher turnover between 06:00 and 22:00.
    day = (quiet,) * 24 + (busy,) * 64 + (quiet,) * 8
    turns = (pool[int(draw() * len(pool))] for pool in day * 28)
    rows = tuple(islice(accumulate(turns, xor, initial=opening), 1, None))

    # The chart archive opens with the most recent complete week.
    charts = tuple(((d - 7) * len(day), d * len(day)) for d in range(28, 6, -1))
    # Each check compares two consecutive readings. A slot can be sampled twice.
    starts = (int(draw() * (len(rows) - 1)) for _ in range(168))
    audits = tuple((a, a + 2) for a in starts)
    return {"ordinary": ("ink", rows, charts), "adverse": ("ink", rows, audits)}


def special(payload):
    """Estimate demand from one window, then serve a table or individual slices."""
    kind, rows, requests = payload
    if kind == "ink":
        convert = int.bit_count
    elif kind == "packets":
        convert = Struct("<IhhhH").unpack
    elif kind == "tabs":
        convert = str.expandtabs
    else:
        raise ValueError(kind)

    size = len(rows)
    count = len(requests)
    if count > 1:
        width = len(range(size)[slice(*requests[0])])
        if count * width >= size:
            table = tuple(map(convert, rows))
            return tuple(map(table.__getitem__, starmap(slice, requests)))
        if width == 2:
            # Only skip slice creation for an actual in-bounds pair.
            return tuple(
                (convert(rows[a]), convert(rows[b - 1]))
                if type(a) is int and type(b) is int and 0 <= a and a + 2 == b <= size
                else tuple(map(convert, rows[a:b]))
                for a, b in requests
            )
    return tuple(tuple(map(convert, rows[a:b])) for a, b in requests)
