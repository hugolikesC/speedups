"""Check call binding before and during sums over recurring schedules.

A misplaced argument must fail even for an empty schedule. A correctly
bound but invalid divisor fails only when the loop reaches a remainder.
"""


def cycle_cost(n, offset, period, rate):
    """An ordinary sum accepts positional or named arguments."""
    return sum(((i + offset) % period) * rate for i in range(n))


def access_fees(n, period=7, /, start=0, cutoff=5, price=3):
    """A default does not make a positional-only period a keyword."""
    total = 0
    for i in range(n):
        if (i + start) % period < cutoff:
            total += price
    return total


def dial_positions(n, offset, /, *, slots, step=2):
    """The required dial size must be passed by name."""
    return sum((step * i + offset) % slots for i in range(n))


def shift_pay(days, rate, /, **weekend):
    """A keyword named rate supplies a weekend rate, never the weekday one."""
    return sum(rate if i % 7 < 5 else weekend["rate"] for i in range(days))


def deliveries(n, bins, /, period=3):
    """A late indexing error keeps prior writes. A binding error makes none."""
    total = 0
    for i in range(n):
        slot = i % period
        bins[slot] += 1
        total += slot
    return total


def cases():
    yield cycle_cost, (503, -3, 7, 4), {}
    yield cycle_cost, (17,), {"rate": 2, "period": 5, "offset": -6}
    yield cycle_cost, (8, 1, 4, 2), {"rate": 2}
    yield cycle_cost, (0, 1, 4), {}
    yield cycle_cost, (3, 1, 4, 2, 0), {}
    yield cycle_cost, (0, 0, 0, 5), {}
    yield cycle_cost, (3, 0, 0, 5), {"unknown": 0}
    yield cycle_cost, (4, -2, 5, 1.5), {}

    yield access_fees, (511,), {}
    yield access_fees, (571, 6), {"price": 8, "start": -5}
    yield access_fees, (613,), {"period": 5, "cutoff": 4}
    yield access_fees, (0,), {"period": 0}
    yield access_fees, (), {"n": 11}
    yield access_fees, (14, 7), {"period": 7}
    yield access_fees, (10, 4, 2), {"start": 2}
    yield access_fees, (12, 0), {}
    yield access_fees, (0, 0), {}
    yield access_fees, (9, -4), {"cutoff": -1}
    yield access_fees, (1.5,), {}
    yield access_fees, (16,), {"cutoff": 0, "price": None}
    yield access_fees, (16,), {"cutoff": 1, "price": None}

    yield dial_positions, (73, -3), {"slots": 9, "step": -4}
    yield dial_positions, (6, 3), {"slots": 4}
    yield dial_positions, (6, 3, 4), {}
    yield dial_positions, (0, 3), {}
    yield dial_positions, (6,), {"offset": 3, "slots": 4}
    yield dial_positions, (0, 0), {"slots": 0}
    yield dial_positions, (1, 0), {"slots": 0}

    yield shift_pay, (12, 4), {"rate": 7}
    yield shift_pay, (5, 4), {}
    yield shift_pay, (6, 4), {}
    yield shift_pay, (9,), {"rate": 7}
    yield deliveries, (8, [0, 0, 0]), {}
    yield deliveries, (4, [0, 0]), {}
    yield deliveries, (4,), {"bins": [0, 0, 0]}
    yield deliveries, (5, [0, 0], 2), {"period": 2}
