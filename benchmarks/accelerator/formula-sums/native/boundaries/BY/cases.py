"""Daily storage quotes in cents for a depot awaiting a scheduled pickup.

A signed capacity gap reaches its minimum near pickup. Each policy compares
that gap with zero to decide whether a surcharge applies. Adjacent days can
tie at the minimum. The longest schedules and cubic surcharges deliberately
stress the coefficient limits.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    days = rng.randint(50, 250)
    long_run = rng.randint(10**12, 10**14)
    end = 10**15

    # Each gap is scale * (day - left) * (day - right) + shift.
    curves = [
        (0, 0, 0, 1, 0),
        (1, 0, 0, 1, 0),
        (3, 2, 2, 5 * 10**14, 0),
        (7, 2, 6, 1, 0),
        (days, days - 4, days - 1, 4, 0),
        (days, days - 2, days, 1, 0),
    ]

    # Perturb a tie on the last two days and a single final-day minimum.
    scale = (2 * end - 1) // ((days - 2) * (days - 1))
    last = 44_721_359  # Largest day whose square fits the guard limit.
    for shift in (-1, 0, 1):
        curves.append((days, days - 2, days - 1, scale, shift))
        curves.append((last + 1, last, last, 1, shift))

    # At huge horizons two late roots would overflow the constant term.
    # An early crossing and a distant second root keep the minimum late.
    curves.extend([
        (10**12, 11, 2 * 10**12 - 14, 1, -1),
        (long_run, 5, 2 * long_run - 9, 1, 0),
        (end, 1, 2 * end - 3, 1, 0),
        (end, 1, 2 * end - 1, 1, 1),
    ])

    for n, left, right, scale, shift in curves:
        guard = (scale * left * right + shift, -scale * (left + right), scale)
        base, daily = rng.randint(150, 450), rng.randint(1, 8)
        regular = (base, daily, 0, 0)
        premium = (base + rng.randint(20, 90), daily + 1, rng.randrange(2), 0)
        if n == end:
            premium = (10**6, -10**6, 0, 10**6)
        for op in ("<", "<=", "==", "!=", ">=", ">"):
            yield n, guard, op, premium, regular
