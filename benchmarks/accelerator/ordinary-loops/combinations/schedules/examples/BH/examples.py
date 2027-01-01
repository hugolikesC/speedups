"""Count matching frame numbers on two production line displays.

Both displays start at frame zero and advance at different fixed intervals.
The observation ends before either counter wraps. Each position represents
one tick of the recording clock.

As a separate check, shift the observation window three ticks forward.
For frame lengths 3 and 5 the matches in [0, 10) are at 0, 1, 2 and 5.
Only tick 5 remains in [3, 10).

>>> total(7, 3, 5, 100, 3, 3)
1
>>> _matches(10, 3, 5) - _matches(3, 3, 5)
1
"""


def total(n, a, b, m, u, v):
    return sum(((i + u) // a) % m == ((i + v) // b) % m for i in range(n))


def _matches(n, a, b):
    """Intersect corresponding frame intervals for distinct, unshifted clocks."""
    short, long = sorted((a, b))
    # For frame k the later start is k * long and the earlier end is
    # (k + 1) * short. Their intersection contributes precisely when
    # k * long < n and k * (long - short) < short. Both bounds are strict.
    last = min((n - 1) // long, (short - 1) // (long - short))
    return sum(min(n, (k + 1) * short) - k * long for k in range(last + 1))


def examples():
    """Only the last example shifts the start. At most eight frame numbers can match.

    Every window has n <= m * min(a, b), so the displayed frame numbers
    agree exactly when the underlying frame numbers agree.
    """
    d = 10**12
    cases = (
        (0, 5, 9, 100),
        (1, 11, 7, 100),
        (10, 3, 5, 100),
        # Frame 3 starts at tick 45 on the slower display and ends
        # at tick 48 on the faster one. Frame 4 only touches at tick 60.
        (45, 12, 15, 1_000),
        (46, 15, 12, 1_000),
        (48, 12, 15, 1_000),
        (61, 15, 12, 1_000),
        (2_000, 9, 8, 1_000),
        (360_000_000_123, 120_000_000_000, 100_000_000_000, 10**6),
        (432_000_000_000, 16_666_667, 33_333_334, 10**9),
        # Frame 7 overlaps for exactly one tick, at 7 * (8 * d + 1).
        (56 * d + 7, 7 * d + 1, 8 * d + 1, 10**12),
        (56 * d + 8, 8 * d + 1, 7 * d + 1, 10**12),
        # With nearly equal intervals the recording ends during frame 7.
        (10**15 - 2, 125 * d, 125 * d + 1, 10**12),
        (10**15 - 1, 7_000_000, 8_000_000, 10**12),
        (10**15, 1, 2, 10**15),
    )
    rows = [(n, a, b, m, 0, 0, _matches(n, a, b)) for n, a, b, m in cases]
    rows.append((7, 3, 5, 100, 3, 3, _matches(10, 3, 5) - _matches(3, 3, 5)))
    return rows
