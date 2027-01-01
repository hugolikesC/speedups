"""Exercise signed block counts before and after exact multiples.

Python rounds each quotient down. Reversing the same sequence preserves
the sum, but a one-unit shift can cross many block boundaries. A zero
divisor raises only on a visit, even when the final rate is zero.
"""


def settlement(n, opening, delta, padding, width, rate):
    level = opening
    blocks = 0
    for day in range(n):
        blocks += (level + padding) // width
        level += delta
    return blocks * rate + 13


def drawdown(n, opening, usage):
    balance = opening
    blocks = 0
    for day in range(n):
        blocks += balance // 10
        balance -= usage
    return blocks * 9 - 4


def invoice(n, opening, delta, width, rate):
    level = opening
    blocks = 0
    for day in range(n):
        blocks += level // width
        level += delta
    charge = blocks * rate
    return charge - 4


def surcharge(n, opening, delta, width, rate):
    level = opening
    blocks = 0
    for day in range(n):
        blocks += level // width
        level += delta
    charge = blocks * rate
    return charge - 4 + blocks ** 2


def squared_readings(n, opening, delta, width, rate):
    level = opening
    blocks = 0
    for day in range(n):
        blocks += (level * level + 1) // width
        level += delta
    return blocks * rate - 4


def cases():
    return [
        # Centre the padded readings on zero, then perturb each by one.
        (settlement, (401, -1205, 6, 5, 12, 3), {}),
        (settlement, (401, 1195, -6, 5, 12, 3), {}),
        (settlement, (401, -1205, 6, 4, 12, 3), {}),
        (settlement, (401, -1205, 6, 6, 12, 3), {}),
        # Every quotient is integral. One extra day completes the cancellation.
        (settlement, (512, -3323, 13, -5), dict(width=13, rate=-7)),
        (settlement, (513, -3323, 13, -5), dict(width=13, rate=-7)),
        (drawdown, (407, 1015, 5), {}),
        (drawdown, (407, -1015, -5), {}),
        (drawdown, (3, -1, 0), {}),
        # A negative divisor changes which way a fractional result rounds.
        (settlement, (401, -1205, 6, 6, -12, 3), {}),
        (settlement, (5, 3, -1, -1, -2.0, 8), {}),
        (settlement, (-1, 1, 2, 0, 0, 5), {}),
        (settlement, (385, 1, 2, 0, 0, 0), {}),
        (invoice, (0, -9, 1, 0, 6), {}),
        (invoice, (1, -9, 1, 0, 6), {}),
        (invoice, (399, -9, 1, "12", 6), {}),
        # Compare a single final charge with two different quadratic rules.
        (invoice, (407, 1015, -5, 10, 9), {}),
        (surcharge, (407, 1015, -5, 10, 9), {}),
        (squared_readings, (407, 1015, -5, 10, 9), {}),
        (surcharge, (423, -11, 1, 4, 0), {}),
        (squared_readings, (3, -1, 1, 2, 5), {}),
    ]
