"""Count seconds when two station displays show the same numbered panel.

Each display advances cyclically by one panel at a time. Observations start
one second before both displays advance together. Signed offsets allow the
two rotations to have started in different phases.
"""

from math import lcm


def total(n, a, b, m, u, v):
    return sum(((i + u) // a) % m == ((i + v) // b) % m for i in range(n))


def _case(n, a, b, m, panel_a, panel_b):
    # At second 1 the counters reach panel_a and panel_b. At second 0
    # each is one lower, so their difference is the same at both samples.
    u = a * panel_a - 1
    v = b * panel_b - 1
    difference = panel_a - panel_b

    # In this period both counters advance by multiples of m. Sweep just
    # the tick events. Each constant span contributes once per full period
    # plus its intersection with the last partial period.
    period = m * lcm(a, b)
    repeats, tail = divmod(n, period)
    tick_a = tick_b = 1
    start = answer = 0
    while start < period:
        end = min(tick_a, tick_b, period)
        if difference % m == 0:
            answer += repeats * (end - start) + max(0, min(end, tail) - start)
        if end == tick_a:
            difference += 1
            tick_a += a
        if end == tick_b:
            difference -= 1
            tick_b += b
        start = end
    return n, a, b, m, u, v, answer


def examples():
    boundary = 60 * 10**13
    limit = 10**15
    return [
        _case(0, 4, 6, 5, 0, 5),
        _case(1, 4, 6, 5, 0, 5),
        _case(2, 4, 6, 5, 0, 5),
        # The first solitary tick at second 5 brings the displays together.
        _case(5, 4, 6, 5, 0, 1),
        _case(6, 4, 6, 5, 0, 1),
        _case(61, 6, 4, 5, -2, 2),
        _case(1999, 1, 13, 4, -11, 7),
        # At each 60-second boundary the next shared tick is one second away.
        _case(boundary - 1, 4, 6, 5, 0, 5),
        _case(boundary, 4, 6, 5, 0, 5),
        _case(boundary + 1, 4, 6, 5, 0, 5),
        _case(boundary + 2, 4, 6, 5, 0, 5),
        _case(boundary + 6, 4, 6, 5, 0, 1),
        _case(limit, 3, 7, 8, (1 - limit) // 3, (1 + limit) // 7),
        _case(limit - 1, 8, 2, 3, 4, -3),
        _case(limit - 12, 7, 7, 9, -10, 7),
        _case(10**12 + 27, 9, 10, 1, 13, -2),
    ]
