"""Signed ink adjustments from the usual allowance for each bin label digit.

A short price table works until a missing digit occurs. Extra entries are
irrelevant. Binding errors precede the loop, while an empty range can hide
an invalid subscript. Rates below the allowance contribute credits.
"""


def adjust(first, /, table, *, count=421):
    return sum(table[int(mark)] for label in range(first, first + count)
               for mark in str(label))


def estimate(count=447, *, first=902, table=(4, -5, 0, 1, -2, 1, 3, -3, 6, 3)):
    return sum(table[int(mark)] for label in range(first, count + first)
               for mark in str(label))


def rebound(first, count, *, table):
    # The outer iterable uses the parameters before generator locals bind.
    return sum(table[int(count)] for first in range(first, count + first)
               for count in str(first))


def conflated(first, count):
    # One parameter accidentally serves as both batch size and price table.
    return sum(count[int(mark)] for label in range(first, first + count)
               for mark in str(label))


def dial_order(first, count, table):
    # This table follows positions 1 through 9, then 0.
    return sum(table[int(mark) - 1] for label in range(first, first + count)
               for mark in str(label))


def cases():
    rates = [3, -7, -1, 0, -4, 1, 2, -6, 8, 3]
    shared = rates.copy()
    return (
        (adjust, (807,), {"table": rates.copy()}),
        (adjust, (0, [-3] * 10), {"count": 513}),
        (estimate, (), {}),
        (estimate, (), {"table": rates.copy(), "first": 9984, "count": 389}),
        (rebound, (985, 492), {"table": rates.copy()}),
        # 220 through 222 fit. The fourth label needs index 3.
        (adjust, (220, [-7, 5, 3]), {"count": 3}),
        (adjust, (220, [-7, 5, 3]), {"count": 4}),
        (estimate, (9,), {"first": 8880, "table": tuple(rates[:9])}),
        (estimate, (0,), {"table": (), "first": 39}),
        (adjust, (699, rates + ["spare"]), {"count": 499}),
        (estimate, (409,), {"table": rates + [-99]}),
        (estimate, (2,), {"first": 1110, "table": (1.25, -0.5, None)}),
        (estimate, (402,), {"table": [True, False] * 5}),
        (adjust, (910,), {"table": "0123456789"}),
        (adjust, (10, shared), {"count": shared}),
        (conflated, (72, 0), {}),
        (conflated, (), {"count": 409, "first": 72}),
        (conflated, (72, rates.copy()), {}),
        (adjust, (8, rates.copy()), {"counts": 501}),
        (estimate, (), {"mark": 3, "first": 900}),
        (dial_order, (996, 416, rates.copy()), {}),
        (rebound, (101, 1), {"table": [-3, 8]}),
    )
