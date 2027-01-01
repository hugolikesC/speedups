"""Daily crate handling charges at a produce warehouse.

A comparison of spare storage against a target selects one of two rates
in cents per crate. Deliveries grow by a fixed number of crates each day.
The smallest daily storage margin is either one crate above the target or
one below. Long horizons and steep changes stress exact boundary decisions.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    low_day = rng.randint(3, 100)
    horizon = rng.randint(10**12, 10**15 - 1)
    late_dip = rng.randint(10_000_000, 15_000_000)
    limit = 2 * 10**15

    # With d measured in days from the low point, the margin before
    # shifting by one crate is bend*d*d + slope*d.
    profiles = (
        (2 * low_day + 1, low_day, 1, 0),
        (low_day + 1, low_day, 3, 0),
        # Two adjacent days share the minimum. Between them the curve
        # can touch or cross the target without a matching integer day.
        (2 * low_day + 2, low_day, 4, -4),
        (horizon, late_dip, 8, -8),
        # At the steepest bend the second day is just one crate higher.
        (2, 0, limit, 1 - limit),
        # The largest whole-day centre whose square fits both shifts.
        (10**15, 44_721_359, 1, 0),
        # Steady depletion puts the minimum on the last included day.
        (horizon, horizon - 1, 0, -1),
        (10**15, 10**15 - 1, 0, -2),
    )
    for n, day, bend, slope in profiles:
        crates = rng.randint(30, 160)
        growth = rng.randint(1, 8)
        rate = rng.randint(6, 18)
        regular = rate + rng.randint(1, 5)
        yes = (crates * rate, growth * rate, 0, 0)
        no = (crates * regular, growth * regular, 0, 0)
        for margin in (-1, 1):
            guard = (bend * day * day - slope * day + margin,
                     slope - 2 * bend * day, bend)
            for op in ("<", "<=", "==", "!=", ">=", ">"):
                yield n, guard, op, yes, no
