"""Storage contracts with a daily rate switch at a reserved bin count.

The signed difference between occupancy and the reservation changes by
one or two bins per day. Short contracts compare a standard charge and a
premium in cents. Long contracts stress exact arithmetic with a cubic
debit and credit or a one-cent adjustment to a large common charge.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    days = rng.randint(4, 250)
    fee = rng.randint(75, 400)
    rise = rng.randint(1, 8)
    standard = (fee, rise, 0, 0)
    premium = (fee + rng.randint(10, 60), rise + 1, 0, 0)

    end = 10**15
    debit = (fee, rise, 0, 10**6)
    credit = (-fee, -rise, 0, -(10**6))
    adjusted = (fee + 1, rise, 0, 10**6)

    for op in ("<", "<=", "==", "!=", ">=", ">"):
        for direction in (-1, 1):
            step = 2 * direction
            # At two bins per day, one bin moves the crossing half a day.
            # Bracket the penultimate day, keeping a day on either side.
            for n, yes, no in ((days, premium, standard), (end, debit, credit)):
                for offset in (-1, 0, 1):
                    initial = -direction * (2 * (n - 2) + offset)
                    yield n, (initial, step, 0), op, yes, no

            # Reach the reservation exactly on the last billed day.
            # For equality tests also end the same contract one day sooner.
            guard = (-direction * (end - 1), direction, 0)
            if op in ("==", "!="):
                yield end - 1, guard, op, adjusted, debit
            yield end, guard, op, adjusted, debit

            # Reach it on the first unbilled day, at the guard limit.
            yield end, (-step * end, step, 0), op, premium, standard
