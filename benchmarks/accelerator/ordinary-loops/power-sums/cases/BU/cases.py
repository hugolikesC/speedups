"""Test when Python constructs the inner range and evaluates a grid charge.

An empty outer range hides an invalid inner step. Once a row is reached,
even equal endpoints require a valid step. An empty row skips the charge
itself. The full grids include large offsets and exact cancellation.
"""


def penalty(left, right, dx, low, high, dy):
    score = -23
    for x in range(left, right, dx):
        for y in range(low, high, dy):
            difference = x - y
            cube = difference ** 3
            score += (cube ** 2) ** 2
    return score


def signed(left, right, dx, low, high, dy):
    return sum(((x - y) ** 3) ** 3
               for x in range(left, right, dx)
               for y in range(low, high, dy))


def scaled(rows, low, high, step, divisor):
    score = 11
    for row in range(rows):
        for column in range(low, high, step):
            score -= (row + column) ** 2 // divisor
    return score


def changing_step(first, stop, low, high):
    score = 0
    for row in range(first, stop):
        for column in range(low, high, row):
            score += row * column
    return score


def cases():
    p = 10**15 - 500
    return [
        # Equal endpoints, a stride pointing away, and a zero stride.
        (penalty, (p, p + 390, 1, p, p, 1), {}),
        (penalty, (p + 389, p, -1, p, p + 6, -3), {}),
        (penalty, (p, p + 391, 1, p, p, 0), {}),
        (penalty, (p, p, 1, p, p + 5, 0), {}),
        (penalty, (p, p + 1, -1, p, p + 1, None), {}),

        # 384 cells, 391 cells with unequal strides and 400 wide differences.
        (penalty, (-p, -p + 16, 1, -p, -p + 24, 1), {}),
        (penalty, (p, p + 34, 2, p + 1, p + 70, 3), {}),
        (penalty, (p + 19, p - 1, -1, -p, -p + 20, 1), {}),

        # Equal coordinate sets cancel in the odd power. The next sets differ.
        (signed, (p, p + 20, 1, p + 19, p - 1, -1), {}),
        (signed, (p + 35, p, -1, p, p + 11, 1), {}),
        (signed, (0, -1, 1, p, p + 1, 0), {}),
        (signed, (0, 501, 1, p, p + 1), {"dy": None}),
        (signed, (0, 385, 1, p, p, -7), {}),

        # The invalid step takes precedence over division by zero.
        (scaled, (0, 1, 0, 0, 0), {}),
        (scaled, (425, 1, 0, 1, 0), {}),
        (scaled, (425, 0, 0, 0, 0), {}),
        (scaled, (409, 0, 1, 1, 0), {}),
        (scaled, (27, -10, 20, 2, 2), {}),

        # Row -1 has a legal empty range. Row 0 cannot construct one.
        (changing_step, (-1, 389, 0, 0), {}),
        (changing_step, (1, 391, 11, 12), {}),
    ]
