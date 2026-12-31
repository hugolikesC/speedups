"""Exact controls for schedules ending inside a period."""

from math import comb


def cases():
    horizon = 10**15
    edge = 1 << 63

    # Before the first reset, the swap and adjustment give (-1,3,3)
    # and then (4,-4,11). A completed period would forget all inputs.
    opening = (
        "opening", (3, -2, 5),
        (
            ((0, 1, 0, 1), (0, 0, 1, -2), (1, 0, 0, 0)),
            ((0, 0, -1, 7), (1, -1, 0, 0), (0, 0, 0, 11)),
            ((0, 0, 0, 0), (0, 0, 0, 6), (0, 0, 0, 0)),
            ((0, -1, 0, 0), (0, 0, 1, 0), (1, 0, 0, 0)),
        ),
        2, (4, -4, 11),
    )

    # The first pair subtracts one from both fields. The full period
    # adds (5,-3), leaving one more pair to apply.
    turns = (
        "turns", (5, -2),
        (
            ((0, -1, 4), (1, 0, 0)),
            ((0, 1, -1), (-1, 0, 3)),
            ((1, 0, 6), (0, 1, -2)),
        ),
        5, (9, -6),
    )

    # Two sign reversals make the four charges 13,-5,17,15 times
    # the opening quantity. The extra charge is 13000.
    upper = (
        "upperedge", (2807, 1000),
        (
            ((1, 13, 0), (0, -1, 0)),
            ((1, 5, 0), (0, -1, 0)),
            ((1, 17, 0), (0, 1, 0)),
            ((1, 15, 0), (0, 1, 0)),
        ),
        4 * ((edge - 1) // 40000) + 1, (edge - 1, -1000),
    )

    # The auxiliary register returns to 137 each period. Billing
    # subtracts 47239 per period and 16151 in the first two steps.
    q, remainder = divmod(edge, 47239)
    lower = (
        "loweredge", (16151 - remainder, 137),
        (
            ((1, 1, 0), (0, 1, 7)),
            ((1, -2, -16000), (0, 1, -13)),
            ((1, 1, -4000), (0, 1, 6)),
            ((1, 0, -18000), (0, 1, 1)),
            ((1, 0, -9219), (0, 1, -1)),
        ),
        5 * q + 2, (-edge, 131),
    )

    # Each period adds five units and charges twice its opening stock
    # plus ten. The next step records and charges the pre-delivery stock.
    q = horizon // 3
    stock = 5 + 5 * q
    bill = -11 + 20 * q + 5 * q * (q - 1)
    delivery = (
        "delivery", (5, -11, 99),
        (
            ((1, 0, 0, 7), (1, 1, 0, 0), (1, 0, 0, 0)),
            ((1, 0, 0, -3), (2, 1, 0, 0), (0, 0, 1, 1)),
            ((1, 0, 0, 1), (-1, 1, 0, 0), (0, 0, 0, -7)),
        ),
        horizon, (stock + 7, bill + stock, stock),
    )

    # Successive partial sums give binomial coefficients. Only the
    # first three accumulators receive the final round's update.
    q = (horizon - 1) // 4
    cascade = (
        "cascade", (0, 0, 0, 0),
        (
            ((1, 0, 0, 0, 1), (0, 1, 0, 0, 0), (0, 0, 1, 0, 0), (0, 0, 0, 1, 0)),
            ((1, 0, 0, 0, 0), (1, 1, 0, 0, 0), (0, 0, 1, 0, 0), (0, 0, 0, 1, 0)),
            ((1, 0, 0, 0, 0), (0, 1, 0, 0, 0), (0, -1, 1, 0, 0), (0, 0, 0, 1, 0)),
            ((1, 0, 0, 0, 0), (0, 1, 0, 0, 0), (0, 0, 1, 0, 0), (0, 0, 1, 1, 0)),
        ),
        horizon - 1, (q + 1, comb(q + 2, 2), -comb(q + 3, 3), -comb(q + 3, 4)),
    )

    # A phase-specific deposit enters slot zero after each right rotation.
    # After sixteen shifts every slot has received exactly one deposit.
    start = tuple(3 * i - 21 for i in range(16))
    deposits = tuple((i + 1) * (50000 if i % 2 else -50000) for i in range(16))
    shift = tuple(tuple(int(j == (i - 1) % 16) for j in range(16)) for i in range(16))
    schedule = tuple(tuple(row + (delta if i == 0 else 0,) for i, row in enumerate(shift))
                     for delta in deposits)
    q, r = divmod(horizon - 3, 16)
    settled = tuple(start[i] + q * deposits[15 - i] for i in range(16))
    output = tuple(settled[(i - r) % 16] + (deposits[r - i - 1] if i < r else 0)
                   for i in range(16))
    carousel = ("carousel", start, schedule, horizon - 3, output)

    # The final prefix replaces a large provisional amount by a small
    # adjustment. Both answers fit despite the completed period's size.
    x = 37 + 11 * ((horizon - 1) // 2)
    revision = (
        "revision", (37, -9),
        (
            ((1, 0, 0), (2, 0, -7)),
            ((1, 0, 11), (1000000, 0, 3)),
        ),
        horizon - 1, (x, 2 * x - 7),
    )

    return opening, turns, upper, lower, delivery, cascade, carousel, revision
