"""Carton counts for single-product stock transfers."""

from itertools import permutations
from operator import itemgetter


def label():
    return "Shipping cartons for warehouse stock transfers"


def unique(seed, n):
    """Create catalog lines for products stocked at one to four sites."""
    rows = []
    for i in range(n):
        block, slot = divmod(i, 8)
        product = 4 * block + (0, 0, 0, 0, 1, 1, 2, 3)[slot]
        code = (236227 * seed + 1490821 * product) % (512 * 256 * 256)
        rest, x = divmod(code, 512)
        z, y = divmod(rest, 256)
        units = (seed + 73 * product + 137 * slot) % 1000
        spec = (x + 100) * 1000000 + (y + 60) * 1000 + z + 50
        rows.append(spec * 1000 + units)
    return tuple(rows)


def convert(item):
    """Return standard cartons required, or -1 for manual packing."""
    spec, units = divmod(item, 1000)
    if not units:
        return 0
    ab, c = divmod(spec, 1000)
    a, b = divmod(ab, 1000)
    if not (a and b and c):
        return -1
    capacity = max((600 // x) * (400 // y) * (300 // z)
                   for x, y, z in permutations((a, b, c)))
    return (units + capacity - 1) // capacity if capacity else -1


def fast(items):
    """Share capacity across quantities and expand repeated transfer lines."""
    repeats = len(items) >= 32 and len(set(items[:32])) <= 16
    rows = dict.fromkeys(items) if repeats else items
    capacities = {}
    get = capacities.get
    answers = []
    append = answers.append
    for item in rows:
        spec, units = divmod(item, 1000)
        if not units:
            append(0)
            continue
        capacity = get(spec)
        if capacity is None:
            ab, c = divmod(spec, 1000)
            a, b = divmod(ab, 1000)
            if not (a and b and c):
                capacity = 0
            elif a > 400:
                # Only the 600 mm axis can take the first side.
                capacity = (600 // a) * max((400 // b) * (300 // c),
                                            (400 // c) * (300 // b))
            else:
                la, lb, lc = 600 // a, 600 // b, 600 // c
                wa, wb, wc = 400 // a, 400 // b, 400 // c
                ha, hb, hc = 300 // a, 300 // b, 300 // c
                capacity = max(la * wb * hc, la * wc * hb,
                               lb * wa * hc, lb * wc * ha,
                               lc * wa * hb, lc * wb * ha)
            capacities[spec] = capacity
        append((units + capacity - 1) // capacity if capacity else -1)
    if repeats:
        return itemgetter(*items)(dict(zip(rows, answers)))
    return tuple(answers)
