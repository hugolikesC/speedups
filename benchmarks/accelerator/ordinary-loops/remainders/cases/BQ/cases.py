"""Check which range a remainder belongs to and when filters run.

An outer filter can skip construction of an invalid inner range. A later
filter can protect a zero divisor, but swapping the filters loses that
protection. The roster also makes skipped and repeated reads observable.
"""


def shift_pay(n, offset, period, limit):
    """One schedule with a fixed positive period in the control cases."""
    return sum(3 * i + 2 for i in range(n) if (2 * i + offset) % period < limit)


def active_bays(days, bays, step, cycle):
    """Only selected days construct the inner, possibly descending range."""
    return sum(10 * day + bay
               for day in range(days) if day % 3 == 1
               for bay in range(bays, 0, step) if (bay - day) % cycle < 2)


def earlier_slots(days, period):
    """Each inner sum has a different upper bound and captures its day."""
    return sum(sum((slot - day) % period for slot in range(day))
               for day in range(days) if day % 2 == 0)


def guarded_loads(bins, capacity):
    """Empty bins should not reach the remainder test."""
    return sum(load for size in range(bins) for load in range(capacity)
               if size > 0 if load % size == 0)


def late_guard(bins, capacity):
    """A guard after the remainder test cannot prevent its exception."""
    return sum(load for size in range(bins) for load in range(capacity)
               if load % size == 0 if size > 0)


def roster(days, widths, period):
    """Each selected day consumes one width, including empty shifts."""
    return sum(1 + slot for day in range(days) if day % 2 == 1
               for slot in range(widths.pop(0)) if (day + slot) % period == 1)


def cases():
    yield shift_pay, (0, -1, 0, 2), {}
    yield shift_pay, (1, -1, 5, 4), {}
    yield shift_pay, (19, 2, 5, 5), {}
    yield shift_pay, (481, -3, 7, 3), {}
    yield shift_pay, (502, 4, 6), {"limit": 1}

    yield active_bays, (1, 7, 0, 4), {}
    yield active_bays, (2, 7, 0, 4), {}
    yield active_bays, (4, 7, 1, 0), {}
    yield active_bays, (4, 7, -1, 0), {}
    yield active_bays, (9, 7, -2, 5), {}
    yield active_bays, (8, 9, -1, -3), {}
    yield active_bays, (30, 48, -1, 7), {}

    yield earlier_slots, (2, 0), {}
    yield earlier_slots, (3, 0), {}
    yield earlier_slots, (12, 5), {}
    yield earlier_slots, (13, -4), {}
    yield earlier_slots, (44, 11), {}

    for fn in (guarded_loads, late_guard):
        yield fn, (0, 7), {}
        yield fn, (4, 0), {}
        yield fn, (1, 1), {}
        yield fn, (7, 12), {}

    yield roster, (1, [4], 0), {}
    yield roster, (4, [0, 0, 3], 0), {}
    yield roster, (4, [0, 3, 5], 0), {}
    yield roster, (6, [4, 2, 6, 8], 3), {}
