"""Check charges on a repeating schedule with unrestricted slot cutoffs.

Only the slot number wraps. Reducing the cutoff modulo the period can
turn an empty selection into a nonempty one. Clamping to an endpoint
can also create a spurious equality. Negative divisors move the range
of possible remainders to the other side of zero.
"""


def before(n, period, limit):
    return sum(3 * i + 2 for i in range(n) if (5 * i - 3) % period < limit)


def from_slot(n, period, limit):
    total = 0
    for i in range(n):
        if (5 * i - 3) % period >= limit:
            total += 4 * i + 3
        else:
            total += i + 1
    return total


def one_slot(n, period, slot):
    return sum((i + 1) ** 2 for i in range(n) if (4 - 3 * i) % period == slot)


def other_slots(n, period, slot):
    return sum((i + 1) ** 2 for i in range(n) if slot != (4 - 3 * i) % period)


def through(n, period, last):
    return sum(3 * i + 2 for i in range(n) if (5 * i - 3) % period <= last)


def excess(n, period, last, units):
    return sum((3 * i + 2) // units for i in range(n) if (5 * i - 3) % period > last)


def below_minus_one(n, period):
    return sum(i + 1 for i in range(n) if (i + 2) % period < -1)


def cases():
    """Probe both endpoints, impossible slots and evaluation of skipped work."""
    for period, cutoffs in (
        (7, (-8, -1, 0, 3, 6, 7, 14)),
        (1, (-1, 0, 1)),
        (-7, (-14, -7, -6, -3, 0, 1)),
    ):
        for cut in cutoffs:
            yield before, (37, period, cut), {}
            yield from_slot, (37, period), {"limit": cut}
            yield one_slot, (53, period, cut), {}
            yield other_slots, (53, period), {"slot": cut}

    # A zero divisor in the charge matters only for selected slots.
    for last in (-1, 0, 5, 6, 7):
        yield through, (120, 7, last), {}
        yield excess, (120, 7, last, 1), {}
        yield excess, (12, 7, last), {"units": 0}

    # A zero divisor in the test itself matters at the first iteration.
    for period in (0, 1, 7, -7):
        for n in (0, 1, 17):
            yield below_minus_one, (n, period), {}

    for limit in (-1, 7):
        yield before, (0, 0, limit), {}
        yield before, (1, 0, limit), {}
        yield from_slot, (517, 7, limit), {}

    # A step of one full period makes an erroneous wrapped match persist.
    for fn, slot in ((one_slot, -2), (other_slots, 4)):
        yield fn, (503, 3, slot), {}
