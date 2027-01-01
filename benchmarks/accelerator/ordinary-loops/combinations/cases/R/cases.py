"""Changing box dimensions with similar loops that use names differently.

A for target replaces the old binding on every pass. Updated dimensions
can affect later increments or the final price. The ledger keeps its first
write even if the second write raises an exception.
"""


def volume(n, width, height, depth, growth=1):
    amount = 0
    for t in range(n):
        amount += width * height * depth
        width += growth
        height -= 1
        depth += 2
    return amount


def credit(n, width, height, depth, rate):
    setup = width + height
    balance = -2
    for t in range(n):
        area = width * height
        balance -= area * depth + setup * t
        width -= 2
        height += 1
        depth -= 1
    return balance * rate + 3


def final_price(n, width, height, depth):
    amount = 0
    for t in range(n):
        amount += width * height * depth
        width += 1
        height -= 1
        depth += 2
    return amount * width + 3


def fresh_width(n, width, height, depth):
    amount = 0
    for width in range(n):
        amount += width * height * depth
        width += 1
        height -= 1
        depth += 2
    return amount


def last_charge(n, width, height, depth):
    amount = 5
    for amount in range(n):
        amount += width * height * depth
        width += 1
        height -= 1
        depth += 2
    return amount


def changing_growth(n, width, height, depth):
    amount = 0
    for t in range(n):
        amount += width * height * depth
        height -= 1
        width += height
        depth += 2
    return amount


def recorded(n, width, height, depth, ledger):
    amount = 0
    for t in range(n):
        amount += width * height * depth
        width += 1
        height -= 1
        depth += 2
        ledger[t % 2] += amount
    return amount


def cases():
    run = (701, 8, 900, 3)
    small = (3, 7, 5, 2)
    return (
        (volume, run, {}),
        (volume, run, {"growth": -2}),
        (volume, (5, 1.5, 4, 3), {}),
        (volume, (0, None, 1, 2), {}),
        (credit, (903, 2000, 7, 1500), {"rate": 4}),
        (credit, small + (-3,), {}),
        (final_price, run, {}),
        (final_price, small, {}),
        (fresh_width, run, {}),
        (fresh_width, (3, None, 5, 2), {}),
        (last_charge, run, {}),
        (last_charge, small, {}),
        (last_charge, (0, 7, 5, 2), {}),
        (changing_growth, run, {}),
        (changing_growth, small, {}),
        (recorded, run, {"ledger": [5, -1]}),
        (recorded, small + ([10],), {}),
        (recorded, small + ((0, 0),), {}),
        (recorded, (0, 1, 1, 1, None), {}),
    )
