"""Exact controls for periodic increments, charges, credits and reversals."""


def _charge(change, price):
    # The price applies to the updated quantity, including this step's change.
    return ((1, 0, change), (price, 1, price * change))


def _rotation(ticks):
    # Fifteen counters share a register. Rotate the last counter to the
    # front, increment it, then add eleven times its new value to the bill.
    counts = tuple(5 + 3 * i for i in range(15))
    state = counts + (41,)
    moves = tuple(
        tuple(int(j == (i - 1) % 15) for j in range(16)) + (int(i == 0),)
        for i in range(15)
    )
    step = moves + ((0,) * 14 + (11, 1, 11),)
    laps, rest = divmod(ticks, 15)
    final = tuple(counts[(i - rest) % 15] + laps + int(i < rest) for i in range(15))
    billed = laps * sum(counts) + 15 * laps * (laps + 1) // 2
    billed += sum(counts[15 - rest:]) + rest * (laps + 1)
    return "rollingaccounts", state, (step,), ticks, final + (41 + 11 * billed,)


def cases():
    horizon = 10**15
    boundary = 922337203685477
    # At step j the running quantity is -23 + 3*j.
    charge = 11 + 13 * (3 * horizon * (horizon + 1) // 2 - 23 * horizon)

    # At step j the increment is 3+2*j and the quantity is 8+3*j+j*(j+1).
    t = horizon - 1
    quantity = 8 + 3 * t + t * (t + 1)
    cumulative = 8 * t + 3 * t * (t + 1) // 2 + t * (t + 1) * (t + 2) // 3
    ramp = ((1, 0, 0, 2), (1, 1, 0, 2), (-7, -7, 1, -14))

    # An undo removes the charge on the present quantity before decrementing.
    sale = _charge(1, 999989)
    undo = ((1, 0, -1), (-999989, 1, 0))
    reversals = (sale,) * 8 + (undo,) * 8
    remaining = -1000000 + 999989 * (5 * 999990 + 15)

    return (
        (
            "firstcharge", (5, 17), (_charge(3, 7), _charge(-2, -4)),
            1, (8, 73),
        ),
        (
            "alternatingcredit", (-4, 50),
            (_charge(5, 3), _charge(-2, -7), _charge(0, 4)),
            5, (2, 54),
        ),
        (
            "steadyvolume", (-23, 11), (_charge(3, 13),),
            horizon, (3 * horizon - 23, charge),
        ),
        (
            "risingcredit", (3, 8, 19), (ramp,),
            t, (3 + 2 * t, quantity, 19 - 7 * cumulative),
        ),
        (
            "upperbalance", (9, 4807), (_charge(2, 1000), _charge(-2, 1000)),
            boundary, (11, 2**63 - 1),
        ),
        (
            "lowerbalance", (2, -808),
            (_charge(2, -2500), _charge(2, -2500), _charge(-4, -2500)),
            boundary, (6, -(2**63)),
        ),
        _rotation(horizon),
        (
            "partialrefund", (999990, -1000000), reversals,
            horizon - 5, (999995, remaining),
        ),
    )
