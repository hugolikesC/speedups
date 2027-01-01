"""Python keeps the low bits of large products and cancels them exactly.

A unit change near a squared root can remove a single discounted row.
Products on either side of the coefficient limit must stay exact. A
zero multiplier can drop the degree, while a genuine quartic charge or
cubic comparison must still give the ordinary loop's result.
"""


def signed_cubes(n, unit, split):
    # The sixteenth powers of 65535 and 65536 need 256 and 257 bits.
    total = 11
    for i in range(n):
        square = unit * unit
        fourth = square * square
        eighth = fourth * fourth
        factor = eighth * eighth
        price = factor if i < split else -factor
        total += price * i * i * i
    return total


def near_root(n, scale, shift):
    total = 0
    for i in range(n):
        offset = scale * (i - 512) + shift
        if offset * offset <= 1:
            price = -3
        else:
            price = 5
        total += price * (i + 1)**3
    return total


def cancel_cube(n, scale, boundary):
    total = -4
    for i in range(n):
        scaled = scale * i
        cube = scaled * scaled * scaled
        price = cube + i if cube + i*i <= cube + boundary else cube - i
        total -= price - cube
    return total


def branch_degree(n, cut, extra):
    total = 1
    for i in range(n):
        delta = i - cut
        square = delta * delta
        price = delta if i < cut else 1 + extra * square
        total += price * square
    return total


def guard_degree(n, cut, coefficient):
    total = 0
    for i in range(n):
        delta = i - cut
        price = 4 if coefficient * delta**3 > 1 else -5
        total += price * delta * delta
    return total


def digit_cost(n, base, scale):
    # Zero digits also cost one unit. Leading zeros are absent.
    total = 2
    for number in range(n):
        while number:
            number, digit = divmod(number, base)
            total -= (scale * digit - 1) * (scale * digit - 1) * (scale * digit - 1)
    return total


def cases():
    scale = 10**15
    return (
        (signed_cubes, (703, 65535, 337), {}),
        (signed_cubes, (703, 65536, 337), {}),
        (signed_cubes, (3, -65535, 2), {}),
        (near_root, (1025, scale, scale - 1), {}),
        (near_root, (1025, scale, scale - 2), {}),
        (near_root, (513, -scale), {"shift": 0}),
        (cancel_cube, (894, scale, 511**2), {}),
        (cancel_cube, (894, -scale, 511**2 - 1), {}),
        (branch_degree, (612, 301, 0), {}),
        (branch_degree, (612, 301, 1), {}),
        (branch_degree, (11, 4, -7), {}),
        (guard_degree, (700, 350, 0), {}),
        (guard_degree, (700, 350, -scale), {}),
        (digit_cost, (725, 10, scale), {}),
        (digit_cost, (8, 2, -scale), {}),
        (digit_cost, (0, 10, scale), {}),
    )
