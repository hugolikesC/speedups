"""Digit charges around changes in label length, including large rebates.

The two square charges distinguish negating the base from negating its
square. Other cases use an adjustable exponent, a product of squares or
a charge that also depends on the remaining prefix of the label.
"""


def invoice(n, base, fee, linear, square, cube):
    total = 0
    for value in range(n):
        while value:
            value, digit = divmod(value, base)
            total += fee + linear * digit + square * digit**2 + cube * digit**3
    return total


def squared_negative(n, rate):
    total = 7
    for label in range(n):
        value = label
        while value:
            digit = value % 10
            value //= 10
            total += rate * (-digit)**2 - digit**3
    return total


def negative_square(n, rate):
    total = 7
    for label in range(n):
        value = label
        while value:
            digit = value % 10
            value //= 10
            total += rate * -digit**2 - digit**3
    return total


def adjustable(n, power):
    total = 0
    for value in range(n):
        while value:
            value, digit = divmod(value, 10)
            total += digit**power
    return total


def two_squares(n, rate):
    total = 0
    for value in range(n):
        while value:
            value, digit = divmod(value, 10)
            total += rate * digit**2 * (digit - 1)**2
    return total


def prefix_rebate(n, base, rate):
    total = 0
    for value in range(n):
        while value:
            value, digit = divmod(value, base)
            total += rate * digit**3 - value**2
    return total


def cases():
    large = 2**96 + 37
    tests = [
        (invoice, (n, 10, -17, 4, -3, 1), {})
        for n in (-1, 0, 1, 2, 9, 10, 11, 999, 1000, 1001)
    ]
    tests.extend([
        (invoice, (511, 2, 0, large, 1, -large), {}),
        (invoice, (512, 2, -large, 1, large, -1), {}),
        (invoice, (513, 2, large, -large, 0, 0), {}),
        (invoice, (1297, 36, 0, 0, 0), {"cube": -(2**63)}),
        (invoice, (400, 16, 1, -2, 3, -0.125), {}),
        (invoice, (17, 3, True, False, -1, True), {}),
        (invoice, (401, 0, 0, 0, 0, 1), {}),
        (invoice, (400.0, 10, 0, 0, 0, -1), {}),
    ])
    for fn in (squared_negative, negative_square):
        for n, rate in ((1, None), (400, None), (11, -3), (401, large), (402, -1)):
            tests.append((fn, (n,), {"rate": rate}))
    # Label ten is the first to expose a zero digit to a negative power.
    powers = ((10, -1), (11, -1), (400, -2), (401, 0), (402, 3), (403, 4), (6, 0.5))
    for n, power in powers:
        tests.append((adjustable, (n, power), {}))
    tests.extend([
        (two_squares, (12, -7), {}),
        (two_squares, (501, large), {}),
        (prefix_rebate, (8, 8, -9), {}),
        (prefix_rebate, (9, 8, -9), {}),
        (prefix_rebate, (550, 8, large), {}),
    ])
    return tests
