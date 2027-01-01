"""Check when an integer remainder must actually be evaluated.

Empty ranges and skipped branches can leave a zero divisor untouched.
A zero multiplier or a comparison with an impossible threshold can still
require the remainder. Swapping two guards can therefore change the result.
"""


def booked(n, period, quota):
    """Even a zero quota leaves the comparison's left operand live."""
    total = 0
    for i in range(n):
        if (3 * i - 4) % period < quota:
            total += 2 * i + 1
    return total


def usage(n, period, rate):
    """Multiplication evaluates both operands, even when the rate is zero."""
    return sum(rate * ((5 * i - 3) % period) for i in range(n))


def delayed(n, start, period):
    return sum(i + 1 for i in range(n)
               if i >= start and (i - 2) % period == 0)


def reserve(n, period, quota, backup):
    """The second schedule matters only when the first rejects a slot."""
    return sum(i + 1 for i in range(n)
               if i % period < quota or i % backup == 0)


def guard_first(n, period):
    return sum(i + 1 for i in range(n)
               if period != 0 and (i - 1) % period == 0)


def guard_last(n, period):
    return sum(i + 1 for i in range(n)
               if (i - 1) % period == 0 and period != 0)


def peak(n, slot, period, rate):
    """Only the selected slot incurs the variable charge."""
    return sum(rate * ((2 * i + 1) % period) if i % 8 == slot else 1
               for i in range(n))


def cases():
    for n in (0, 1, 83):
        yield booked, (n, 7, 3), {}
        yield booked, (n, 0, 0), {}
        yield usage, (n, 0, 0), {}
        yield guard_first, (n, 0), {}
        yield guard_last, (n, 0), {}

    yield booked, (511, 9, 4), {}
    yield usage, (516, 11, -3), {}
    yield usage, (64, -5, 2), {}
    yield usage, (1, 0, 3), {}
    yield guard_first, (32, 4), {}
    yield guard_last, (32, 4), {}

    # Each guard first reaches its deferred remainder at index seven.
    for n in (6, 7, 8):
        yield delayed, (n, 7, 0), {}
        yield reserve, (n, 9, 7), {"backup": 0}
        yield peak, (n, 7, 0), {"rate": 0}

    yield delayed, (120, -1, 5), {}
    yield reserve, (120, 7, 7, 0), {}
    yield reserve, (120, 7, 3, 5), {}
    yield reserve, (8, 0, 0, 1), {}
    yield peak, (120, 8, 0, 2), {}
    yield peak, (120, 7, 5, -2), {}
