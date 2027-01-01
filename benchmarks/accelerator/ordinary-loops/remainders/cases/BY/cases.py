"""A cyclic billing slot can affect both eligibility and the amount owed.

A shared divisor does not imply a shared slot. A separate price cycle may
also have an invalid divisor that the original loop never reaches.
"""


def slot_price(n, phase, period):
    """Unfiltered control with a changing multiplier."""
    return sum((i + 1) * ((2 * i + phase) % period) for i in range(n))


def opening_fee(n, phase, period, cutoff):
    """A step of two can miss the entire eligible window."""
    total = 0
    for i in range(n):
        if (2 * i + phase) % period < cutoff:
            total += i + 1
    return total


def opening_price(n, phase, period, cutoff):
    """The multiplier and the filter depend on the very same slot."""
    return sum(
        (i + 1) * ((2 * i + phase) % period)
        for i in range(n)
        if (2 * i + phase) % period < cutoff
    )


def adjacent_price(n, phase, period):
    """At a reset the preceding slot wraps to the far end of the cycle."""
    total = 0
    for i in range(n):
        if (phase - 3 * i) % period == 0:
            total += (phase - 3 * i - 1) % period
        else:
            total += (phase - 3 * i + 1) % period
    return total


def renewal_price(n, phase, period, tariff=7):
    """Evaluate the independent price cycle only on renewal steps."""
    return sum(
        (i - phase) % tariff for i in range(n) if (i + phase) % period == 0
    )


def cases():
    for n, phase, period, cutoff in (
        (0, 1, 0, 1), (1, 1, 0, 1), (1, -1, 5, 4), (8, 0, 1, 1),
        (17, -1, 6, 1), (17, -1, 6, 2), (21, 8, -5, -2),
        (64, -3, 7, 4), (119, 5, 9, 0), (120, 5, 9, 9), (601, -11, 13, 8),
    ):
        yield slot_price, (n, phase, period), {}
        yield opening_fee, (n, phase, period, cutoff), {}
        yield opening_price, (n, phase, period), {"cutoff": cutoff}
    for args in ((1, 0, 5), (2, 3, 5), (13, -4, 6), (19, 6, -7), (599, 9, 12)):
        yield adjacent_price, args, {}
    yield renewal_price, (27, -2, 5), {}
    yield renewal_price, (37, 1, 5), {"tariff": 5}
    yield renewal_price, (43, 2, 7), {"tariff": -4}
    # The first renewal is at i = 4, exactly outside the shorter range.
    for n in (4, 5):
        yield renewal_price, (n, 1, 5), {"tariff": 0}
        yield renewal_price, (n, 1, 5), {"tariff": []}
        yield renewal_price, (n, 1, 5), {"tariff": 2.0}
