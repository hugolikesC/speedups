"""Count seconds when two station displays show the same notice.

Each cycles through three or four notices. A notice stays up for a fixed
number of seconds that divides one minute. The two schedules can start at
different points in their cycles, including before the reference time.
"""

from math import lcm


def total(n, a, b, m, u, v):
    return sum(((i + u) // a) % m == ((i + v) // b) % m for i in range(n))


def _notices(width, m, shift, period):
    """Spell out one display cycle, then rotate it to the starting second."""
    cycle = "".join(label * width for label in "ABCD"[:m])
    # Reducing a negative shift wraps it into the same block of seconds.
    start = shift % len(cycle)
    return (cycle[start:] + cycle[:start]) * (period // len(cycle))


def _count(n, a, b, m, u, v):
    # Both displays repeat after m times a common multiple of their dwell
    # times. This gives a word of at most 240 seconds for these schedules.
    period = m * lcm(a, b)
    left = _notices(a, m, u, period)
    right = _notices(b, m, v, period)
    prefix = [0]
    for first, second in zip(left, right):
        prefix.append(prefix[-1] + (first == second))
    cycles, extra = divmod(n, period)
    return cycles * prefix[-1] + prefix[extra]


def examples():
    boundary = 240 * 10**12
    schedules = [
        (0, 10, 15, 3, 0, 0),
        (1, 5, 10, 4, -1, 0),
        (1, 5, 10, 4, -1, -1),
        (59, 4, 5, 3, 0, -1),
        (60, 4, 5, 3, 0, -1),
        (61, 4, 5, 3, 0, -1),
        (241, 60, 12, 4, -60, 11),
        (1999, 6, 15, 3, -10**15, 10**15),
        (boundary - 1, 12, 15, 4, 12, 15),
        (boundary, 12, 15, 4, 12, 15),
        (boundary + 1, 12, 15, 4, 12, 15),
        (10**12 + 37, 20, 20, 3, 0, -20),
        (10**13 + 1, 15, 15, 4, 57, -3),
        (10**14 + 11, 30, 10, 3, 7, -19),
        (10**15 - 1, 3, 2, 4, 10**15, -10**15),
        (10**15, 5, 60, 3, -10**15, 10**15),
    ]
    return [(*args, _count(*args)) for args in schedules]
