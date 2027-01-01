"""Probe exact cancellation before and after the degree-twelve limit.

Different products can represent the same monomial. A small charge between
them must survive, and a zero charge must leave the opening balance intact.
Changing a coefficient can restore degree thirteen. A zero numerator still
requires a valid divisor whenever the loop runs.
"""


def shifted_square(start, stop, stride, rate):
    return sum(
        ((x ** 3) ** 2) ** 2 + rate * (x - start) ** 2 - ((x ** 2) ** 2) ** 3
        for x in range(start, stop, stride)
    )


def zero_charge(start, stop, scale):
    balance = 73
    for x in range(start, stop):
        sixth = (x ** 3) ** 2
        balance -= scale * sixth ** 2 - (scale * sixth) * (x ** 2) ** 3
    return balance


def cube_after_cancellation(start, stop):
    balance = -31
    for x in range(start, stop):
        peak = ((x ** 2) ** 3) ** 2
        adjustment = peak + x - start - peak
        balance += adjustment ** 3
    return balance


def mixed_grid(left, right, low, high, price):
    balance = 41
    for x in range(left, right):
        for y in range(low, high):
            joint = (x * y) ** 3
            correction = price * (x + y) ** 2 - 1
            balance -= joint ** 2 + correction - (x ** 3 * y ** 3) ** 2
    return balance


def thirteenth(start, stop, credit, debit):
    return sum(
        credit * ((x ** 3) ** 2) ** 2 * x + 3 * x - debit * x * ((x ** 2) ** 2) ** 3
        for x in range(start, stop)
    )


def divided_zero(n, divisor):
    balance = 11
    for x in range(n):
        peak = ((x ** 3) ** 2) ** 2
        balance += (peak - peak) // divisor
    return balance


def cases():
    edge = 10 ** 15
    return [
        (shifted_square, (edge - 1152, edge, 3, 7), {}),
        (shifted_square, (-edge + 1153, -edge, -3), {"rate": -7}),
        (shifted_square, (edge, edge - 1, -2, 5), {}),
        (shifted_square, (5, 8, 0, 2), {}),
        (zero_charge, (-edge, -edge + 511, -9), {}),
        (zero_charge, (edge - 401, edge), {"scale": 0}),
        (zero_charge, (3, 3, 1), {}),
        (cube_after_cancellation, (edge - 601, edge), {}),
        (cube_after_cancellation, (-3, 4), {}),
        (mixed_grid, (edge - 17, edge, -edge, -edge + 23, 2), {}),
        (mixed_grid, (-8, 8, -12, 12), {"price": -1}),
        (mixed_grid, (1, 401, 0, 0, 3), {}),
        (thirteenth, (edge - 503, edge, 11, 11), {}),
        (thirteenth, (edge - 503, edge, 11, 10), {}),
        (thirteenth, (-7, 8, 2, 9), {}),
        (divided_zero, (400, 3), {}),
        (divided_zero, (400, 0), {}),
        (divided_zero, (0, 0), {}),
    ]
