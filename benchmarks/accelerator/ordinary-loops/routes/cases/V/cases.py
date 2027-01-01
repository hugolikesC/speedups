"""Compare two schedules, usually by walking the shorter range.

Swapping both ranges preserves their intersection. Sequential reassignment
can lose one range, a slice can discard a hit, and a one-tick offset makes
the direction of the comparison observable. Recording a swap also matters
when there is nothing left to count.
"""


def common(start, stop, step, begin, end, gap):
    a = range(start, stop, step)
    b = range(begin, end, gap)
    if len(a) > len(b):
        a, b = b, a
    return sum(i in b for i in a)


def filtered(start, stop, step, begin, end, gap):
    a = range(start, stop, step)
    b = range(begin, end, gap)
    if len(b) < len(a):
        a, b = b, a
    return sum(1 for i in a if i in b)


def counted(start, stop, step, begin, end, gap):
    a = range(start, stop, step)
    b = range(begin, end, gap)
    if len(a) >= len(b):
        a, b = b, a
    hits = 0
    for i in a:
        if i in b:
            hits += 1
    return hits


def overwritten(start, stop, step, begin, end, gap):
    a = range(start, stop, step)
    b = range(begin, end, gap)
    if len(a) > len(b):
        a = b
        b = a
    return sum(i in b for i in a)


def clipped(start, stop, step, begin, end, gap):
    a = range(start, stop, step)
    b = range(begin, end, gap)
    if len(a) > len(b):
        a, b = b, a[1:]
    return sum(1 for i in a if i in b)


def next_tick(start, stop, step, begin, end, gap):
    a = range(start, stop, step)
    b = range(begin, end, gap)
    if len(a) > len(b):
        a, b = b, a
    return sum(i + 1 in b for i in a)


def recorded(start, stop, step, begin, end, gap, log):
    a = range(start, stop, step)
    b = range(begin, end, gap)
    if len(a) > len(b):
        a, b = b, a
        log.append(len(a))
    return sum(i in b for i in a)


def cases():
    shared = (0, 3600, 4, 2988, -6, -6)
    reversed_order = shared[3:] + shared[:3]
    offset = (0, 2400, 3, 1499, -1, -3)
    tied = (0, 1000, 2, 1, 1001, 2)
    descending = (17, -2200, -5, 19, -2320, -4)
    empty = (4, 18, 3, 8, 20, -2)
    first_only = (1, 9, 2, 1, 3, 2)
    samples = (shared, reversed_order, offset, tied, descending, empty,
               first_only, (False, True, True, 4, -1, -2), (5, 5, -1, 7, 7, 4))
    tests = [(fn, args, {}) for fn in (common, filtered, counted) for args in samples]
    for fn in (overwritten, clipped, next_tick):
        tests.extend((fn, args, {}) for args in (shared, reversed_order, offset, tied, first_only))
    tests.extend([
        (recorded, empty, {"log": []}),
        (recorded, shared, {"log": [2]}),
        (recorded, reversed_order, {"log": None}),
        (recorded, shared, {"log": None}),
        (common, (4, 4, 0, 1, 9, 2), {}),
        (filtered, (5, 5, 1), {"begin": 0, "end": 0, "gap": False}),
        (counted, (0, 9, 1.0, 0, 2, 1), {}),
        (common, shared[:3], {"begin": 2988, "end": -6, "gap": -6}),
    ])
    return tests
