"""Test inclusive slot limits at wraparound and at the last iteration.

Losing equality can change a fee, suppress a division error or omit an
entry from the caller's list of accepted dispatches.
"""


def intake_fee(n, start, step, period, limit):
    """Charge through the last eligible slot, including that slot."""
    return sum(
        (i + 1) ** 2 for i in range(n) if (step * i + start) % period <= limit
    )


def overtime(n, start, step, period, minimum):
    """The countdown can approach the threshold from above or stay on it."""
    total = 0
    for i in range(n):
        total += 4 * i + 3 if (start - step * i) % period >= minimum else -2
    return total


def group_fee(n, period, limit, group_size):
    """A zero group size matters only when the group rate is selected."""
    return sum(
        12 // group_size if limit >= (2 * i - 1) % period else 1
        for i in range(n)
    )


def record_dispatches(n, period, first, last, accepted):
    """A window of one slot still records every visit to that slot."""
    total = 0
    for i in range(n):
        if first <= i % period <= last:
            accepted.append(i)
            total += 1
    return total


def cases():
    # Stop just before, on and after slot 3, then end on it many cycles later.
    for n in (3, 4, 5, 599):
        yield intake_fee, (n, 0, 1, 7, 3), {}
    for limit in (-1, 0, 6, 7):
        yield intake_fee, (8, 0, 1, 7), {"limit": limit}
    # The only reachable slots are 10, 2 and 6.
    for limit in (1, 2, 3):
        yield intake_fee, (64, -2, 4, 12, limit), {}
    yield intake_fee, (9, 0, 1, -5, -2), {}
    yield intake_fee, (0, 2, 1, 0, 0), {}
    yield intake_fee, (1, 2, 1, 0, 0), {}

    for n in (2, 3, 4, 605):
        yield overtime, (n, -1, 1, 7, 4), {}
    for minimum in (0, 6, 7):
        yield overtime, (15, 0, 1, 7), {"minimum": minimum}
        yield overtime, (24, -3, 0, 9, minimum), {}

    for n in (1, 2):
        yield group_fee, (n, 7, 1), {"group_size": 0}
    yield group_fee, (12, 7, 1, 4), {}
    yield group_fee, (0, 0, 0, 0), {}
    for first, last in ((0, 0), (6, 6), (2, 4), (4, 2)):
        yield record_dispatches, (15, 7, first, last), {"accepted": [-1]}
