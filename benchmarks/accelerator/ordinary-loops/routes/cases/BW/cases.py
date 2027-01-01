"""Conditional tariffs with credits, exact cutoffs and large signed amounts.

The selected arm may change for a single period. Reading the other arm
early could change the result type, raise an exception or consume a credit.
"""


def stepped(n, change, early, late):
    total = 0
    for i in range(n):
        price = early if i < change else late
        total += (i + 1) * price
    return total


def discount(n, centre, limit, allowance, rate=3):
    total = 19
    for i in range(n):
        gap = i - centre
        price = allowance - gap**2 if gap**2 <= limit else rate * gap
        total -= (i + 1) * price
    return total


def settlement(n, opening, step, rebate):
    total = -7
    for i in range(n):
        balance = opening + step * i
        price = -rebate * (i + 1)**3 if balance == 0 else balance
        total += price
    return total


def conversion(n, last, amount, divisor):
    total = 0
    for i in range(n):
        price = amount if i <= last else amount // divisor
        total += price
    return total


def with_credits(n, expiry, regular, credits):
    total = 0
    for i in range(n):
        price = regular + credits.pop() if i < expiry else regular
        total += price
    return total


def cases():
    large = 2**54 + 3
    edge = (large + 23)**2
    return [
        (stepped, (0, None, None, None), {}),
        (stepped, (1, 0, -5, 7), {}),
        (stepped, (401, 177, -40, 120), {}),
        (stepped, (415, -large, 11, -large), {}),
        (stepped, (415, large, large, -11), {}),
        (stepped, (513, 512, large, -large**2), {}),
        (stepped, (389, 389, 9), {"late": None}),
        (stepped, (389, 388, 9), {"late": None}),
        (stepped, (4, 3, 4, 0.5), {}),
        (stepped, (True, 1, False, True), {}),
        (stepped, (4.0, 1, 9, 7), {}),
        (discount, (400, 199, 0, -11), {}),
        (discount, (403, 202, 16, 20), {"rate": -8}),
        (discount, (390, -4, -1, None), {}),
        (discount, (410, 30000000, (30000000 - 409)**2, 80), {}),
        (discount, (80, -large, edge - 1, -large), {}),
        (discount, (80, -large, edge, -large), {}),
        (discount, (8, 0, 49, 12), {"rate": None}),
        (discount, (8, 0, 48, 12), {"rate": None}),
        (settlement, (501, 1500, -3, 27), {}),
        (settlement, (501, 1501, -3, 27), {}),
        (settlement, (407, -400 * large, large, -large), {}),
        (settlement, (6, 0, 0, -4), {}),
        (settlement, (6, -1, 0, None), {}),
        (settlement, (6, -1, 1, None), {}),
        (conversion, (397, 396, -49, 0), {}),
        (conversion, (397, 395, -49, 0), {}),
        (conversion, (8, -2, 77, -6), {}),
        (with_credits, (6, -1, 90, []), {}),
        (with_credits, (405, 2, 95, [8, -12, -20]), {}),
        (with_credits, (4, 3, 105, [-6, -8]), {}),
        (with_credits, (2, 1, 11), {"credits": [None]}),
    ]
