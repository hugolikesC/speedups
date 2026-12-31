"""Analytic load histograms for large signed levels and coincident edges."""


def _stack(a, b, level):
    """Split a plateau into legal coincident intervals."""
    sign = -1 if level < 0 else 1
    copies, tail = divmod(abs(level), 1_000_000)
    rows = ((a, b, sign * 1_000_000),) * copies
    return rows + ((a, b, sign * tail),) if tail else rows


def cases():
    u = 1_000_000
    h = 10**15
    q = h // 4
    d = h // 10
    s = 1 << 31
    wrap = 1 << 32

    # A handover at tick 5 replaces an equal load with no change in level.
    ridge = ((3, 7, u), (1, 5, u), (5, 9, u), (4, 8, 1 - u))
    trough = ((4, 9, -u), (0, 5, -u), (2, 7, 750000), (6, 6, u), (7, 9, u))

    # Four equal quarters, with two pairs that alias in 32 bits.
    signbit = (_stack(0, 2*q, s) + _stack(2*q, h, -s)
               + ((0, q, -1), (3*q, h, -1)))

    # The first and last ticks are idle. Perturb the two inside edges.
    rollover = _stack(1, h-1, wrap) + ((h-3, h-1, 1), (1, 2, -1))

    # Cancel all but one unit for six tenths of the horizon. Two of
    # these tenths become idle, and one has a residual load of -2.
    p = wrap + 17
    residual = (_stack(0, h, -p) + _stack(d, 7*d, p-1)
                + ((2*d, 4*d, 1), (5*d, 6*d, -1)))

    # All 200000 rows change state at the same interior boundary.
    switch = ((2, 5, -u), (0, 2, u)) * 100000
    peak = 100000 * u

    # Each half is a mirrored staircase on a nonzero base. The central
    # rung lasts two ticks. Every other rung appears twice for one tick.
    n = 83
    base = 2106 * u
    steps = (_stack(0, 2*n, base) + _stack(2*n, 4*n, -base)
             + tuple((i, 2*n-i, u) for i in range(n))
             + tuple((2*n+i, 4*n-i, -u) for i in range(n)))
    levels = [base + i*u for i in range(1, n+1)]
    stairs = tuple((-x, 2) for x in reversed(levels)) + tuple((x, 2) for x in levels)

    # Truncating time coordinates to 32 bits would overlay opposite pulses.
    a = h - wrap - 1
    twins = _stack(h-1, h, s+1) + _stack(a, a+1, -s-1)

    return (
        ("ridge", 12, ridge, ((0, 4), (1, 1), (u, 3), (u+1, 3), (2*u, 1))),
        ("trough", 9, trough, ((-1250000, 1), (-u, 2), (-250000, 4), (0, 2))),
        ("signbit", h, signbit, ((-s-1, q), (-s, q), (s-1, q), (s, q))),
        ("rollover", h, rollover, ((0, 2), (wrap-1, 1), (wrap, h-5), (wrap+1, 2))),
        ("residual", h, residual, ((-p, 4*d), (-2, d), (-1, 3*d), (0, 2*d))),
        ("switch", 5, switch, ((-peak, 3), (peak, 2))),
        ("steps", 4*n, steps, stairs),
        ("twins", h, twins, ((-s-1, 1), (0, h-2), (s+1, 1))),
    )
