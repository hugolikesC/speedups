"""Count matching display readings while one display stays on a single value.

A position is one tick. The slow display is observed within a single step,
sometimes ending exactly one tick before it changes. The other display
can pass through zero or wrap many times. Either one can appear first.
"""


def total(n, a, b, m, u, v):
    return sum(((i + u) // a) % m == ((i + v) // b) % m for i in range(n))


def _case(n, a, b, m, u, v, swap=False):
    # The first counter stays at u // a before swapping. Translate the
    # second clock so the matching block starts at residue zero.
    target = (u // a) % m
    start = v - target * b

    def prefix(x):
        # Each full period contains b matches, then at most b in the tail.
        # Floor division keeps the tail nonnegative even left of zero,
        # where this prefix is the negative count on [x, 0).
        turns, tail = divmod(x, m * b)
        return turns * b + min(tail, b)

    answer = prefix(start + n) - prefix(start)
    if swap:
        return n, b, a, m, v, u, answer
    return n, a, b, m, u, v, answer


def examples():
    limit = 10**15
    return [
        _case(0, 9, 2, 4, -1, -11),
        _case(1, 7, 3, 5, -1, -1, swap=True),
        _case(2, 10, 1, 2, 8, -1),
        _case(6, 8, 2, 3, 2, -2, swap=True),
        _case(11, 12, 4, 7, -11, -6),
        _case(12, 12, 5, 3, 24, -16, swap=True),
        _case(1025, 2048, 31, 7, -2048, 999),
        _case(1999, 2001, 5, 1, 2, -41, swap=True),
        _case(limit, limit, 1, limit, -limit, 1),
        _case(limit - 1, limit, 13, 7, 1, -limit, swap=True),
        _case(10**12 + 1, 10**12 + 1, 10**12, 19, 0, -1),
        _case(10**12 + 13, 10**14, 10**12, limit, -10**14, 5 - 10**12, swap=True),
        _case(10**14, 10**14, 999983, 333, 2 * 10**14, limit),
        _case(10**13, 10**14, 10**9, limit, -limit, 0, swap=True),
    ]
