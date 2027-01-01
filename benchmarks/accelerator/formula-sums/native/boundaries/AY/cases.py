"""Switch daily rental prices in cents as usage departs from a forecast.

Usage starts exactly on target. The first bill distinguishes strict from
inclusive rules because the two rates already differ on day zero. Extended
schedules also test signed adjustments at the coefficient limits.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    days = rng.randint(14, 250)
    change = rng.randint(2, days - 2)
    rate = rng.randint(400, 2500)
    rise = rng.randint(1, 8)
    discount = (rate - rng.randint(10, 200), rise, 0, 0)
    standard = (rate, rise + 1, 0, 0)

    # Each guard has the form x * (slope + curve * x). Include two
    # consecutive ties, a repeated root and a tie throughout the rental.
    short = (
        (0, 1, 0),
        (1, -1, 0),
        (2, -1, 1),
        (3, 1, -1),
        (days, 0, 1),
        (days, 0, -1),
        (days, 0, 0),
        (days, 1 - 2 * change, 2),
    )

    end = 10**15
    limit = 2 * end
    span = rng.randint(10**12, end)
    return_day = rng.randint(2, span - 2)
    # Two guards nearly cancel on day one. Others return to the target
    # in the middle, on the last day, just before it or just outside.
    long = (
        (span, limit, 0),
        (span, -limit, 0),
        (end, limit - 1, -limit),
        (end, limit, 1 - limit),
        (span, -return_day, 1),
        (end, 2 - limit, 2),
        (end, limit - 3, -2),
        (end, -limit, 2),
    )
    cap = 10**6
    charge = (cap, -cap, cap, cap)
    credit = (-cap, cap, 1 - cap, -cap)

    for op in ("<", "<=", "==", "!=", ">=", ">"):
        for n, slope, curve in short:
            yield n, (0, slope, curve), op, discount, standard
        for n, slope, curve in long:
            yield n, (0, slope, curve), op, charge, credit
