"""Count minutes when two rotating duty boards show the same crew.

Each board cycles through m crews and advances at most twice during
these observations. A shift of -1 starts one minute before a handover
and +1 starts one minute after it. The opening minute counts.
"""


def total(n, a, b, m, u, v):
    return sum(((i + u) // a) % m == ((i + v) // b) % m for i in range(n))


def _count(n, a, b, m, u, v):
    """The boards agree exactly when the tick counts differ by a multiple of m."""
    gap = u // a - v // b
    events = [(n, 0)]
    for interval, shift, change in ((a, u, 1), (b, v, -1)):
        # A tick at zero is already in the gap. Even for negative shifts,
        # shift % interval gives the elapsed minutes since the last tick.
        first = interval - shift % interval
        assert first + 2 * interval >= n
        for tick in (first, first + interval):
            if tick < n:
                events.append((tick, change))

    # Each old gap applies up to but excluding the next tick. Simultaneous
    # changes leave no minutes between them, regardless of their order.
    start = matches = 0
    for stop, change in sorted(events):
        if gap % m == 0:
            matches += stop - start
        gap += change
        start = stop
    return matches


def examples():
    trillion = 10**12
    limit = 10**15
    half = limit // 2
    inputs = (
        (0, 13, 17, 7, -1, 1),
        (1, 5, 7, 4, -1, 22),
        (9, 5, 7, 4, -1, 1),
        (11, 5, 7, 4, 1, -1),
        (17, 8, 9, 2, -1, -1),
        (25, 13, 12, 1, 12, -11),
        (22, 11, 11, 5, -12, -10),
        (1601, 827, 801, 13, 1653, 802),
        (2 * trillion + 1, trillion, trillion + 1, 7, -1, 1),
        (2 * trillion - 1, trillion, trillion - 1, 2, 1 - trillion, -trillion),
        (limit, 480 * trillion, 750 * trillion, 4, 0, -1),
        (limit, limit, limit, 3, -limit, limit),
        (limit, limit, limit - 2, 2, limit - 1, -limit),
        (limit, half - 1, half + 1, 2, -limit, limit),
        (limit, half, half + 1, limit, half + 1, half),
        (limit, half, half, 3, 1, half + 1),
    )
    return [args + (_count(*args),) for args in inputs]
