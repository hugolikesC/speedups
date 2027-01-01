"""Daily equipment hire with a fixed fee, a waiver or a credit in cents.

A booking balance is compared with zero to select the day's price. It can
stay exactly on target for a whole contract, stay above or below it, or
touch the target briefly. The longest contracts and largest rates test
integer limits. Opposite flat rates make a one-day difference easy to see.
"""

from random import Random


def _flat(cents):
    return cents, 0, 0, 0


def cases(seed):
    rng = Random(seed)
    fee = _flat(rng.randint(75, 350))
    credit = _flat(-rng.randint(10, 65))
    free = _flat(0)
    debit_limit, credit_limit = _flat(10**6), _flat(-10**6)
    days = rng.randint(16, 250)
    pivot = rng.randint(3, days - 4)
    half = rng.randint(5 * 10**11, 5 * 10**14 - 1)
    end = 10**15

    # Hold each schedule fixed across all comparisons to isolate ties.
    for op in ("<", "<=", "==", "!=", ">=", ">"):
        yield 0, (0, 0, 0), op, free, credit
        yield 1, (0, 0, 0), op, credit, fee

        # No slope or curvature. Swap the prices on the long contracts.
        for sign, yes, no in ((0, fee, credit), (1, free, fee), (-1, credit, free)):
            yield days, (sign, 0, 0), op, yes, no
            yield end, (2 * end * sign, 0, 0), op, no, yes

        # Cross the target, touch from either side, or tie on successive days.
        yield days, (-pivot, 1, 0), op, fee, free
        yield days, (pivot * pivot, -2 * pivot, 1), op, credit, fee
        yield days, (-pivot * pivot, 2 * pivot, -1), op, fee, credit
        yield days, (pivot * (pivot + 1), -2 * pivot - 1, 1), op, free, credit

        # Move a switch from an exact day to the gap just before it.
        yield 2 * half, (half, -1, 0), op, debit_limit, credit_limit
        yield 2 * half, (2 * half - 1, -2, 0), op, debit_limit, credit_limit

        # Two ties one day inside the ends, then two ties at the ends.
        yield end, (end - 2, 1 - end, 1), op, credit_limit, free
        yield end, (0, end - 1, -1), op, free, debit_limit
