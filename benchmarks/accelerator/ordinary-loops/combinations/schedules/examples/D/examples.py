"""Count seconds when two shuttle boards display the same route number.

Both boards cycle through m routes at the same interval in these examples.
Their clocks can be ahead of or behind the start of the observation.
"""


def total(n, a, b, m, u, v):
    return sum(((i + u) // a) % m == ((i + v) // b) % m for i in range(n))


def _matches(n, tick, m, u, v):
    # At phase x of the first board's tick, the second board is q steps
    # ahead until x + r reaches tick. Then it is q + 1 steps ahead.
    # Python divmod keeps r nonnegative even if the second clock lags.
    q, r = divmod(v - u, tick)
    split = tick - r

    # Count seconds before the split in the first partial tick, all full
    # ticks and the final partial tick. An aligned start has no partial head.
    phase = u % tick
    head = min(n, (-u) % tick)
    full, tail = divmod(n - head, tick)
    before = min(head, max(0, split - phase)) + full * split + min(tail, split)

    # Each part agrees precisely when its step difference is a multiple
    # of m. With one route both parts count, and with r = 0 only one exists.
    return (before if q % m == 0 else 0) + (n - before if (q + 1) % m == 0 else 0)


def examples():
    # Each row supplies the duration, common tick, route count and offsets.
    schedules = (
        (0, 9, 4, -1, 0),
        (1, 9, 4, -1, 0),
        (1, 9, 4, 0, 1),
        (4, 10, 3, 3, 6),
        (5, 10, 3, 3, 6),
        (23, 7, 3, 2, -1),
        (1999, 11, 6, -47, 26),
        (1998, 6, 7, -21, 21),
        (10**15, 7, 3, -93, -88),
        (10**15 - 17, 10**12 + 39, 2, 10**15, -(10**15)),
        (7 * 10**14 + 3, 99_999_937, 1, -(10**15), 10**15),
        (10**15 - 1, 10**15, 10**15, 7, 10**14),
        (10**12 + 1, 1, 10**15, -(10**15), 10**15),
        (10**14 + 17, 1_000_003, 4, 1, 2_500_008),
        (10**15 - 37, 1_234_567_891, 37, -50_000_000_001, -5_000_000_000),
        (10**12 + 71, 10**15, 10**15, -1, 1),
    )
    return [
        (n, tick, tick, m, u, v, _matches(n, tick, m, u, v))
        for n, tick, m, u, v in schedules
    ]
