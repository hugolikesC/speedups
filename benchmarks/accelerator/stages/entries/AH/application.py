"""Route packing tickets by parcel dimensions and gross weight."""

import itertools
import operator


def label():
    return "Parcel packing tickets to shipping weight bands"


def make(seed, n, k):
    # Two odd strides permute the power-of-two grid of parcel specifications.
    tickets = []
    for i in range(n):
        cell = (seed * 337_103 + (i % k) * 748_809_157) % (2**31)
        sides, contents = divmod(cell, 16384)
        pair, z = divmod(sides, 32)
        x, y = divmod(pair, 64)
        dimensions = (x + 8) * 10000 + (y + 5) * 100 + (z + 2)
        spec = dimensions * 100000 + 100 + contents
        tickets.append(spec * 10000 + (seed + i) % 10000)
    return tuple(tickets)


def prepare(item):
    """Produce the scale's fixed-width ASCII row without the dispatch number."""
    return b"%011d" % (item // 10000)


def finish(value):
    """Read a scale row and return the half-kilogram band or manual routing."""
    a = int(value[:2])
    b = int(value[2:4])
    c = int(value[4:6])
    longest = max(a, b, c)
    if longest > 70 or 2 * (a + b + c) - longest > 210:
        return b"MANUAL"
    grams = int(value[6:])
    dimensional_grams = (a * b * c + 4) // 5
    chargeable = max(grams, dimensional_grams)
    if chargeable > 15000:
        return b"MANUAL"
    return b"BOX-%02d" % ((chargeable + 499) // 500)


def fast(items):
    """Group by the numeric equivalent of a scale row before decoding it."""
    specs = tuple(map(operator.floordiv, items, itertools.repeat(10000)))
    routes = dict.fromkeys(specs, b"MANUAL")
    bands = [None] * 31
    for spec in routes:
        dimensions, grams = divmod(spec, 100000)
        if grams > 15000:
            continue
        pair, c = divmod(dimensions, 100)
        a, b = divmod(pair, 100)
        longest = max(a, b, c)
        if longest > 70 or 2 * (a + b + c) - longest > 210:
            continue

        # In fifths of a gram, the volume in cubic centimetres is exact.
        load = max(5 * grams, a * b * c)
        if load > 75000:
            continue
        band = (load + 2499) // 2500
        code = bands[band]
        if code is None:
            bands[band] = code = b"BOX-%02d" % band
        routes[spec] = code

    if len(routes) == len(specs):
        return tuple(routes.values())
    # A repeated specification implies at least two positional results.
    return operator.itemgetter(*specs)(routes)
