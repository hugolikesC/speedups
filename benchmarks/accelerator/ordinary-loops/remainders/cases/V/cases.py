"""Check recurring charges at the boundary between slots.

With a one-slot cycle every position is zero. A strict cutoff at zero
then selects nothing, while an inclusive cutoff selects every position.
The same shortcut can lose exceptions when the divisor is actually zero.
"""


def before_cutoff(n, step, start, period, cutoff):
    total = 0
    for i in range(n):
        if (step * i + start) % period < cutoff:
            total += 2 * i + 1
    return total


def through_cutoff(n, step, start, period, cutoff):
    return sum(2 * i + 1 for i in range(n) if (step * i + start) % period <= cutoff)


def opening_charge(n, start):
    return sum((i + 1) ** 2 for i in range(n) if (start - i) % 1 == 0)


def later_slots(n, start, period):
    return sum(i + 2 if (start - i) % period > 0 else -1 for i in range(n))


def slot_cost(n, start, period):
    total = 0
    for i in range(n):
        total += (i + 1) * ((start - 3 * i) % period)
    return total


def split_load(n, period, excluded):
    # The exclusion can make an otherwise invalid division unreachable.
    return sum(60 // ((i + 1) % period) for i in range(n)
               if (i + 1) % period != excluded)


def cases():
    """Distinguish equalities, adjacent cutoffs and evaluation on empty ranges."""
    for n, step, start, period, cutoff in (
        (0, 1, 0, 1, 0),
        (1, -3, -5, 1, 0),
        (19, 3, -7, 1, -1),
        (19, 3, -7, 1, 1),
        (601, -4, 13, 1, 0),
        (23, -1, 0, 4, 0),
        (19, 2, 1, 4, 0),
        (37, 5, -3, 7, 2),
        (12, -3, -4, -5, 0),
        (0, 1, 0, 0, 0),
        (1, 1, 0, 0, 0),
    ):
        yield before_cutoff, (n, step, start, period), {"cutoff": cutoff}
        yield through_cutoff, (n, step, start, period, cutoff), {}

    for n in (0, 1, 93, 512):
        yield opening_charge, (n, -9), {}
    for period in (1, 2, 7, -1, -4, 0):
        yield later_slots, (18, 3, period), {}
        yield slot_cost, (11, -5), {"period": period}

    # A zero remainder still affects the type of a nonempty sum.
    yield slot_cost, (0, 4, 1.0), {}
    yield slot_cost, (3, 4, 1.0), {}
    for excluded in (0, 1):
        yield split_load, (10, 1, excluded), {}
        yield split_load, (10, 4, excluded), {}
