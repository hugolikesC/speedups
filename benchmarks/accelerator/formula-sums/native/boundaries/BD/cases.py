"""Daily warehouse charges when forecast occupancy crosses a capacity limit.

A signed occupancy margin selects one of two storage tariffs in cents.
Each pair first excludes the last day at capacity, then adds just that day.
Long schedules stress integer arithmetic. The longest pairs use extreme
charges and credits to exercise the coefficient limits.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    close = rng.randint(12, 98)
    # Last day at capacity, optional other day at capacity, scale of margin.
    schedules = (
        (0, None, 1),
        (1, 1, -1),
        (close, close - 1, -1),
        (249, rng.randint(18, 195), 1),
        (10**12, None, -2000),
        (rng.randint(2 * 10**12, 9 * 10**12), rng.randint(3, 180), 1),
        (rng.randint(10**14, 8 * 10**14), 0, -1),
        (10**15 - 1, 2, -1),
    )
    for end, early, scale in schedules:
        if early is None:
            guard = (-scale * end, scale, 0)
        else:
            # The factored margin is scale * (x - early) * (x - end).
            guard = (scale * early * end, -scale * (early + end), scale)

        base = rng.randint(80, 180)
        trend = rng.randint(1, 5)
        no = (base, trend, 0, 0)
        yes = (base + rng.randint(10, 70), trend + 1, rng.randint(0, 2), 0)
        if end == 249:
            yes = (base + 50, trend, 1, 1)
        elif end == 10**15 - 1:
            yes = (10**6, 1, 1, 10**6)
            no = (-10**6, -1, -1, -10**6)

        for op in ("<", "<=", "==", "!=", ">=", ">"):
            yield end, guard, op, yes, no
            yield end + 1, guard, op, yes, no
