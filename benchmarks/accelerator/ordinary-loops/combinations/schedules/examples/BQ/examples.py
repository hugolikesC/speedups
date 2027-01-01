"""Count seconds when two production displays show the same job label.

Both displays cycle through m labels. Their zero labels start together
at reference second zero. An observation can start before that point
and end before, at or after it.
"""


def total(n, a, b, m, u, v):
    return sum(((i + u) // a) % m == ((i + v) // b) % m for i in range(n))


def _prefix(length, tick, period):
    """Each period matches for its first and last fast tick."""
    cycles, tail = divmod(length, period)
    return 2 * tick * cycles + min(tick, tail) + max(0, tail - (period - tick))


def _window(before, end, a, b, m, turns=0):
    """Observe the integer seconds in [-before, end)."""
    fast, slow = min(a, b), max(a, b)

    # Let q be the fast tick number. For a twofold ratio the counter
    # difference is ceil(q/2), divisible by m at q = 0 or -1 mod 2m.
    # For a ratio of m+1, write q = (m+1)*k + r. The difference is
    # m*k + r, divisible by m exactly when r is 0 or m.
    if slow == 2 * fast:
        period = 2 * m * fast
    else:
        assert slow == (m + 1) * fast
        period = slow

    # Reflection t -> -1-t maps each quotient q to -1-q, preserving
    # equality modulo m. If end is negative, remove the unobserved part.
    left = _prefix(before, fast, period)
    right = _prefix(abs(end), fast, period)
    answer = left + right if end >= 0 else left - right

    # Shifting B by whole turns changes no displayed label.
    return before + end, a, b, m, -before, turns * b * m - before, answer


def examples():
    unit = 10**12
    return [
        _window(3, -3, 1, 2, 2),
        _window(1, 0, 1, 2, 2),
        _window(2, -1, 1, 2, 2),
        _window(3, 3, 3, 6, 4),
        _window(4, 4, 6, 3, 4),
        _window(21, 21, 3, 6, 4),
        _window(22, 22, 3, 6, 4),
        _window(24, 25, 3, 6, 4, -1),
        _window(19, -4, 3, 12, 3),
        _window(31, 29, 10, 2, 4, 1),
        _window(100 * unit, 100 * unit, 2, 4, 1),
        _window(300 * unit + 1, 300 * unit - 1, unit, 2 * unit, 75),
        _window(160 * unit - 1, 160 * unit + 1, 20 * unit, 4 * unit, 4, 1),
        _window(500 * unit, 500 * unit, 1, 2, 250 * unit),
        _window(1000 * unit, -500 * unit, 2 * unit, 200 * unit, 99),
        _window(500 * unit, 500 * unit, 500 * unit, 1000 * unit, 3),
    ]
