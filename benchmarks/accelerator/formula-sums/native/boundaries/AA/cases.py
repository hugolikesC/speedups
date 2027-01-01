"""Daily rental prices selected by a declining promotional balance.

The balance at the start of each day falls by a fixed debit in cents.
It usually crosses zero between days. Matched examples move the starting
balance by one cent around an exact crossing. The largest examples also
exercise signed price limits with a charge and an offsetting rebate.
"""

from random import Random


def _rules(days, balance, debit, yes, no):
    for op in ("<", "<=", "==", "!=", ">=", ">"):
        yield days, (balance, -debit, 0), op, yes, no


def cases(seed):
    rng = Random(seed)
    base = rng.randint(400, 1200)
    premium = rng.randint(20, 90)
    rise = rng.randint(1, 8)
    regular = (base + premium, rise, 0, 0)
    reduced = (base, 0, 0, 0)

    # Crossings before day zero, just inside either end, and just past
    # the last billed day distinguish rounding from clipping the interval.
    for days, balance, debit in (
        (0, 25, 10),
        (1, -1, 7),
        (2, 1, 3),
        (9, 8 * 7 - 1, 7),
        (30, 30 * 11 - 1, 11),
        (250, 123 * 25 + 13, 25),
    ):
        yield from _rules(days, balance, debit, regular, reduced)

    # Hold both prices constant across each group of three comparisons.
    for days, debit in (
        (rng.randint(60, 200), rng.randint(4, 50)),
        (rng.randint(10**12 + 1, 10**13), rng.randint(80, 190)),
    ):
        day = rng.randint(2, days - 3)
        for cent in (-1, 0, 1):
            yield from _rules(days, day * debit + cent, debit, reduced, regular)

    limit = 2 * 10**15
    charge = (10**6, 1, 0, 10**6)
    rebate = (-10**6, 0, -10**6, -1)
    for days, balance, debit in (
        (10**12, 1999 * (10**12 - 1) - 1, 1999),
        (10**15, limit - 3, 2),
        (10**15, limit, 3),
        (10**15, limit - 1, limit),
    ):
        yield from _rules(days, balance, debit, charge, rebate)
