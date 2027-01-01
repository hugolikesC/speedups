"""Probe integer coefficients around the 2048-bit boundary.

Eight squarings of 256 yield 2**2048, one more than the largest
2048-bit positive integer. The linear cases vary the low bits and the
base. The shifted squares cancel down to the tick squared even though
the squares use up to 4097 bits. A degree-12 grid and a degree-13 near miss
test the degree limit separately from the coefficient size.
"""


def linear(n, adjustment, base=256):
    total = 3
    for i in range(n):
        p2 = base ** 2
        p4 = p2 ** 2
        p8 = p4 ** 2
        p16 = p8 ** 2
        p32 = p16 ** 2
        p64 = p32 ** 2
        p128 = p64 ** 2
        p256 = p128 ** 2
        total += (p256 + adjustment) * i
    return total


def shifted(first, stop, step):
    total = 0
    for tick in range(first, stop, step):
        p2 = 256 ** 2
        p4 = p2 ** 2
        p8 = p4 ** 2
        p16 = p8 ** 2
        p32 = p16 ** 2
        p64 = p32 ** 2
        p128 = p64 ** 2
        scale = p128 ** 2
        total += (scale + tick) ** 2 - scale ** 2 - 2 * scale * tick
    return total


def grid(rows, columns, adjustment):
    total = 7
    for row in range(rows):
        for column in range(columns):
            p2 = 256 ** 2
            p4 = p2 ** 2
            p8 = p4 ** 2
            p16 = p8 ** 2
            p32 = p16 ** 2
            p64 = p32 ** 2
            p128 = p64 ** 2
            scale = p128 ** 2
            cube = (row - column) ** 3
            sixth = cube ** 2
            total -= (scale + adjustment) * sixth ** 2
    return total


def odd_power(first, stop):
    total = -1
    for i in range(first, stop):
        p2 = 256 ** 2
        p4 = p2 ** 2
        p8 = p4 ** 2
        p16 = p8 ** 2
        p32 = p16 ** 2
        p64 = p32 ** 2
        p128 = p64 ** 2
        scale = p128 ** 2
        cube = i ** 3
        sixth = cube ** 2
        total += (scale - 1) * sixth ** 2 * i
    return total


def cases():
    edge = 10**15
    return [
        (linear, (0, 1), {}),
        (linear, (1, -1), {}),
        (linear, (2, -4), {}),
        (linear, (384, -1), {}),
        (linear, (385, -1), {}),
        (linear, (385, 0), {}),
        (linear, (385, 1), {}),
        (linear, (401, 0), {"base": 255}),
        (linear, (401, 0), {"base": 257}),
        (shifted, (-edge, -edge + 385, 1), {}),
        (shifted, (edge, edge - 1200, -3), {}),
        (shifted, (-200, 201, 1), {}),
        (shifted, (1, 8, 0), {}),
        (grid, (400, 0, 1), {}),
        (grid, (16, 24, -1), {}),
        (grid, (17, 23, -1), {}),
        (grid, (17, 23, 0), {}),
        (grid, (17, 23, 1), {}),
        (odd_power, (-192, 193), {}),
        (odd_power, (-192, 194), {}),
    ]
