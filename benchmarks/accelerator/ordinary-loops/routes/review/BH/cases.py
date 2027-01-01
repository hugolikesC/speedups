"""Check sign and type changes at the edges of integer loop shortcuts.

True is a valid step of one, but False as a range step raises even for
an empty first schedule. A zero divisor matters only on a visited digit.
A single floating charge can change the result type without changing its
value. A Boolean accumulator stays Boolean only while the loop is empty.
"""


def overlap(first_step, second_step):
    first = range(1050, -1000, first_step)
    second = range(-900, 30, second_step)
    return sum(t in second for t in first)


def digit_cost(n, base, rate):
    cost = -5
    for value in range(n):
        while value:
            value, digit = divmod(value, base)
            cost -= rate * digit**3 + 1
    return cost


def last_charge(n, cutoff, extra):
    total = 0
    for i in range(n):
        fee = -1 if i < cutoff else extra
        total += fee
    return total


def credits(n, start, links, charges):
    total = -2
    state = start
    for i in range(n):
        state = links[state]
        total -= charges[state]
    return total


def with_flag(n, adjustment):
    balance = True
    for i in range(n):
        balance += adjustment if i > 0 else 0
    return balance


def cases():
    return (
        (overlap, (-3, 2), {}),
        (overlap, (-3, True), {}),
        (overlap, (2, False), {}),
        (digit_cost, (512, 2, -3), {}),
        (digit_cost, (512, 8.0, 0), {}),
        (digit_cost, (True, False, -1), {}),
        (digit_cost, (512, 0, 0), {}),
        (last_charge, (600, 599, 0), {}),
        (last_charge, (600, 599), {"extra": -0.0}),
        (last_charge, (600, 600, -0.0), {}),
        (last_charge, (600, 599, None), {}),
        (credits, (701, 0, [1, 2, 0], [-4, 0, 3]), {}),
        (credits, (701, -1, [-1, 0], [False, -0.0]), {}),
        (credits, (600, 1, (1, 0), (0.1, 0)), {}),
        (with_flag, (-2, True), {}),
        (with_flag, (500, False), {}),
    )
