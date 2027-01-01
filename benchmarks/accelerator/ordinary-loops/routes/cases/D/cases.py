"""Check common ticks on opposing schedules, especially a single shared
endpoint. Changing an exclusive stop by one can remove the only meeting.
"""


def common(a, b, s, c, d, t):
    first = range(a, b, s)
    other = range(c, d, t)
    return sum(tick in other for tick in first)


def filtered(a, b, s, c, d, t):
    first = range(a, b, s)
    other = range(c, d, t)
    return sum(1 for tick in first if tick in other)


def shorter(a, b, s, c, d, t):
    first = range(a, b, s)
    other = range(c, d, t)
    if len(first) > len(other):
        first, other = other, first
    return sum(tick in other for tick in first)


def counted(a, b, s, c, d, t):
    first = range(a, b, s)
    other = range(c, d, t)
    hits = 0
    for tick in first:
        if tick in other:
            hits += 1
    return hits


def delayed(a, b, s, c, d, t):
    first = range(a, b, s)
    other = range(c, d, t)
    return sum(tick + 1 in other for tick in first)


def recorded(a, b, s, c, d, t, log):
    first = range(a, b, s)
    other = range(c, d, t)
    hits = 0
    for tick in first:
        if tick in other:
            log.append(tick)
            hits += 1
    return hits


def cases():
    # Crossing zero, the long schedules can meet at their starts or
    # at their last ticks. The next two variants exclude a last tick.
    touch = (0, 1601, 4, 0, -2001, -5)
    last = (-1600, 1, 4, 2000, -1, -5)
    wide = (2, 3003, 6, 3002, 1, -4)
    p, q = 4294967297, 4294967299
    pairs = (
        touch, last,
        (-1600, 0, 4, 2000, -1, -5),
        (-1600, 1, 4, 2000, 0, -5),
        wide,
        (2, 3002, 6, 3002, 1, -4),
        (2, 3003, 6, 3002, 2, -4),
        (2, 3002, 6, 3002, 2, -4),
        (2, 3003, 6, 3001, 1, -4),
        # The shared tick is -7 even though the common period exceeds 2**64.
        (-400*p - 7, 400*p, p, 400*q - 7, -400*q - 8, -q),
        (19, 20, 7, 19, 18, -8),
        (19, 20, 7, 22, 19, -3),
        (19, 20, 7, 22, 18, -3),
        (4, 4, 1, 4, 1, -1),
        (-5, -6, 1, 3, 4, -1),
    )
    tests = []
    for args in pairs:
        tests.append((common, args, {}))
        tests.append((filtered, args[3:] + args[:3], {}))

    tests.extend((
        (shorter, wide, {}),
        (shorter, wide[3:] + wide[:3], {}),
        (shorter, (-500, 501, 1, 500, 499, -3), {}),
        (counted, last, {}),
        (counted, (False, 500, True), dict(c=499, d=-1, t=-2)),
        (delayed, touch, {}),
        (delayed, (2, 3003, 6, 3001, 1, -4), {}),
        (recorded, last, dict(log=[23])),
        (recorded, (13, -4, -3, -2, 16, 3), dict(log=[])),
        # An empty first schedule still requires constructing the second.
        (common, (9, 9, 1, 8, 2, 0), {}),
        (filtered, (6, 0, -1, 3, 8, 1.0), {}),
        (shorter, (0, 80, False, 9, 4, -1), {}),
        (counted, (0, 7, 2, None, -1, -2), {}),
    ))
    return tests
