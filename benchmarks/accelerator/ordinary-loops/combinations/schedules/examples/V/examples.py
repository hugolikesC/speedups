"""Count seconds when two rotating signs show the same production stage.

The signs cycle through stages 0 to m - 1, holding each stage for a or b
seconds. The shifts u and v set their respective positions at second zero.
"""

from math import lcm


def total(n, a, b, m, u, v):
    return sum(((i + u) // a) % m == ((i + v) // b) % m for i in range(n))


def _sign(tick, m, shift, period):
    # Each full turn advances the quotient by m. Reducing the shift by
    # whole turns therefore works even when the sign starts before zero.
    turn = [stage for stage in range(m) for _ in range(tick)]
    start = shift % len(turn)
    return (turn[start:] + turn[:start]) * (period // len(turn))


def _by_period(n, a, b, m, u, v):
    # After this many seconds each sign has made an integer number of turns.
    # The prefix table counts matches before each boundary in one joint cycle.
    period = m * lcm(a, b)
    left = _sign(a, m, u, period)
    right = _sign(b, m, v, period)
    prefix = [0]
    for x, y in zip(left, right):
        prefix.append(prefix[-1] + (x == y))
    turns, tail = divmod(n, period)
    return turns * prefix[-1] + prefix[tail]


def examples():
    rows = [
        (0, 4, 6, 3, 0, 0),
        (1, 6, 8, 4, -1, 0),
        (149, 6, 10, 5, -2, -4),
        (150, 6, 10, 5, -2, -4),
        (151, 6, 10, 5, -2, -4),
        (1877, 9, 15, 7, -45, 31),
        (2000, 18, 12, 6, 0, 0),
        (10**12 - 1, 10, 20, 8, 9, 19),
        (10**12, 8, 12, 5, -8, -13),
        (10**12 + 1, 20, 10, 8, -1, -2),
        (10**13 + 27, 8, 8, 5, 1, -7),
        (10**14 + 11, 8, 8, 5, -9, -12),
        (10**14 + 97, 14, 6, 1, 76, -84),
        # The faster sign gains two stages per slow tick. With four stages
        # the signs match for six seconds in each eighteen-second interval.
        (10**15 - 7, 6, 18, 4, 0, 0),
        (10**15 - 1, 18, 12, 11, 10**15, -10**15),
        (10**15, 12, 18, 11, -10**15, 10**15),
    ]
    return [(*row, _by_period(*row)) for row in rows]
