"""Count matching display ticks while the slower hand stays on one label.

Every window starts and ends inside a single step of the slower hand.
The faster hand may cross many cycles or just reach the matching label
at the very end. Both orientations and negative clock offsets occur.
"""


def total(n, a, b, m, u, v):
    return sum(((i + u) // a) % m == ((i + v) // b) % m for i in range(n))


def _prefix(t, width, period):
    # After shifting the matching label to zero, each cycle contributes
    # its first width ticks. Floor division also gives a signed prefix
    # for t below zero, so differences count intervals crossing the origin.
    cycles, tail = divmod(t, period)
    return cycles * width + min(tail, width)


def _example(n, a, b, m, u, v):
    if a > b:
        label, width, offset = (u // a) % m, b, v
    else:
        label, width, offset = (v // b) % m, a, u
    start = offset - label * width
    period = width * m
    hits = _prefix(start + n, width, period) - _prefix(start, width, period)
    return n, a, b, m, u, v, hits


def examples():
    trillion = 10**12
    limit = 10**15
    return [
        _example(0, 17, 3, trillion + 1, 4, -5),
        _example(1, 2, 13, limit, -1, -4),
        _example(12, 29, 4, trillion + 1, -17, -5),
        _example(64, 5, 101, 7, -11, 126),
        _example(1001, 2053, 23, limit - 3, -4098, -1046),
        _example(1999, 31, 4099, 11, -320, -8190),
        # Twenty complete cycles, followed by a case with partial cycles.
        _example(120 * trillion, 2, 300 * trillion, 3 * trillion, -1, 51 * trillion),
        _example(500 * trillion + 7, limit, 11, 2 * trillion + 1,
                 -900 * trillion, -850 * trillion),
        # Moving the start by one tick admits the first matching display.
        _example(250 * trillion, 625 * trillion, 999983, limit - 21,
                 11 * trillion, -250 * trillion),
        _example(250 * trillion, 625 * trillion, 999983, limit - 21,
                 11 * trillion, 1 - 250 * trillion),
        # Start two ticks into label six. The next cycle is out of reach.
        _example(29 * trillion + 3, 1000003, 73 * trillion, limit,
                 6 * 1000003 + 2, 6 * 73 * trillion + 4),
        _example(limit - 2, limit, 3, trillion + 39, 1, -limit),
        _example(limit - 3, 1, limit, limit, -1, 1 - limit),
    ]
