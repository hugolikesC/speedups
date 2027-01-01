"""Two signs cycle through the same labels, half a full rotation apart.

Each label stays visible for one tick. A full rotation lasts m ticks.
Count the integer times when both signs show the same label.
"""


def total(n, a, b, m, u, v):
    return sum(((i + u) // a) % m == ((i + v) // b) % m for i in range(n))


def _pair(n, tick, m, start, direction=1):
    """Place the second sign half a rotation ahead or behind the first."""
    # Order the signs by offset. For m = 2k their tick numbers differ by k.
    # For m = 2k + 1 we use even tick lengths. The extra half tick rounds
    # the difference to k or k + 1, according to the earlier sign's position
    # within its tick. Floor division gives this rule even before time zero.
    # Both differences lie strictly between 0 and m for m > 1. With a single
    # label both signs always show zero.
    other = start + direction * (m * tick // 2)
    return n, tick, tick, m, start, other, n if m == 1 else 0


def examples():
    return [
        _pair(0, 6, 3, -1),
        _pair(1, 1, 2, 0),
        _pair(2, 8, 3, -5),
        _pair(17, 4, 1, 1, -1),
        _pair(23, 3, 8, -12),
        _pair(25, 10, 5, 0, -1),
        _pair(2000, 64, 31, -993),
        _pair(10**11 + 1, 1, 10**15, 10**15, -1),
        _pair(10**12 - 1, 2, 10**15 - 1, -10**15),
        _pair(10**13 + 7, 10**12, 999, 1, -1),
        _pair(10**15 - 1, 10**15, 4, -10**15),
        _pair(10**15, 10**15, 1, 10**15, -1),
        _pair(10**15, 10**15, 3, -10**15),
        _pair(10**15, 999999999999999, 2, -1),
    ]
