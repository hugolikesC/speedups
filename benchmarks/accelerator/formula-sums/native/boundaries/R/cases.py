"""Equipment rental fees in cents, with a rate change on the penultimate day.

A return inspection can change the fee for one day. A packing period can
change it for both remaining days. Long contracts test the precision of
the cutoff. A second group uses deliberately extreme charges and credits
to make a one-day error visible even for nearly coincident price boundaries.
"""

from random import Random


_OPS = ("<", "<=", "==", "!=", ">=", ">")


def cases(seed):
    rng = Random(seed)
    for n in (3, 8, 250, 10**12, 10**15):
        cutoff = n - 2
        for op in _OPS:
            daily = 100 * rng.randint(25, 120)
            standard = (daily, 0, 0, 0)
            premium = (daily + 25 * rng.randint(5, 80), 0, 0, 0)

            # With a rising guard, > and <= switch the day after equality.
            pivot = cutoff - 1 if op in (">", "<=") else cutoff
            yield n, (-pivot, 1, 0), op, standard, premium

            # Reverse the sign and multiply by a factor positive on every
            # rental day. The guard is (pivot - x) * (x + 2).
            pivot = cutoff - 1 if op in ("<", ">=") else cutoff
            yield n, (2 * pivot, pivot - 2, -1), op, premium, standard

    # A double root isolates inspection day. Adjacent roots cover the last
    # two days with no integer day between them. The largest pair places
    # the constant coefficient just below its permitted magnitude.
    for n, spacing in ((rng.randint(9, 80), 0), (rng.randint(81, 249), 1),
                       (44_721_361, 0), (44_721_361, 1)):
        first = n - 2
        second = first + spacing
        for op in _OPS:
            sign = -1 if op in ("<", ">=") else 1
            guard = (sign * first * second, -sign * (first + second), sign)
            charge = (rng.randint(100, 900), 2, 0, 10**6)
            credit = (-rng.randint(100, 900), 0, -3, -10**6)
            yield n, guard, op, charge, credit
