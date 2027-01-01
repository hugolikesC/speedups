"""Rounding can hide behind a polynomial for the first thirteen samples.

The quotient initially vanishes and the remainder initially equals the
twelfth power. Negative divisors change rounding and remainder signs.
Even a cancelled operation must raise if its zero divisor is reached.
"""


def moment(first, stop, origin):
    return sum((((x - origin)**3)**2)**2 for x in range(first, stop))


def blocks(first, stop, origin, unit):
    total = 0
    for x in range(first, stop):
        sixth = ((x - origin)**3)**2
        total += sixth**2 // unit
    return total


def leftovers(first, stop, origin, unit):
    return sum((((x - origin)**3)**2)**2 % unit for x in range(first, stop))


def grid(rows, columns, divisor):
    total = 5
    for row in range(rows):
        for column in range(columns):
            delta = row - column
            total -= (delta**3 - 2 * delta) % divisor
    return total


def ratio(n, pivot):
    return sum((i - pivot)**2 // (i - pivot) for i in range(n))


def reconstructed(n, divisor):
    total = 0
    for i in range(n):
        value = i**3 - 7 * i**2
        whole = value // divisor
        rest = value % divisor
        total += whole * divisor + rest - value
    return total


def cases():
    origin = 10**15 - 500
    unit = 13**12
    return [
        (moment, (origin, origin + 385, origin), {}),
        (blocks, (origin, origin + 385, origin, unit), {}),
        (leftovers, (origin, origin + 385, origin, unit), {}),
        (blocks, (-193, 193, 0), {"unit": -17}),
        (leftovers, (-193, 193, 0), {"unit": -17}),
        (blocks, (9, 9, 9, 0), {}),
        (blocks, (9, 394, 9, 0), {}),
        (leftovers, (9, 8, 9, 0), {}),
        (leftovers, (9, 394, 9, 0), {}),
        (grid, (16, 24, 7), {}),
        (grid, (17, 24, -7), {}),
        (grid, (500, 0, 0), {}),
        (grid, (0, 500, 0), {}),
        (grid, (16, 25, 0), {}),
        (ratio, (384, 384), {}),
        (ratio, (385, 384), {}),
        (ratio, (701, -1), {}),
        (reconstructed, (700, -11), {}),
        (reconstructed, (0, 0), {}),
        (reconstructed, (700, 0), {}),
    ]
