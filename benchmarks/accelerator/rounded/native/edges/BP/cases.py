"""Abrupt changes over two or three positions in a rounded schedule."""


def cases():
    limit = 10**15
    scale = 10**11
    price = 10**6
    dense = (price,) * 10
    signed = (price, -price) * 5
    cancel = (1,) + (0,) * 8 + (price,)
    lower = (0, 0, price, 0, -price, price, 0, 0, 0, 0)
    linear = (0, 0, -price) + (0,) * 7
    square = (0,) * 5 + (1,) + (0,) * 4

    return (
        # Maximal heights and two opposite cubes leaving two constant units.
        (2, limit, limit, 1, dense),
        (2, -limit, -limit, 1, signed),
        (2, limit, -limit // 2, 1, cancel),
        # A last-position correction in each direction and a half slope.
        (2, limit, -limit, 3, signed),
        (2, -limit, limit - 1, 3, dense),
        (2, limit - 2, 2 - limit, 4, lower),
        # Direct evaluation at the height limit and one numerator step past.
        (2, 8192 * scale, -4096 * scale, scale, dense),
        (2, -8192 * scale - 1, 4096 * scale, scale, signed),
        (2, 2**20, -(2**39), 5, linear),
        # Squared results immediately below, at and above the register limit.
        (2, 2**31 - 1, 0, 1, square),
        (2, 2**31, 0, 1, square),
        (2, -(2**31) - 1, 0, 1, square),

        (3, limit, limit, 1, dense),
        (3, -limit, -limit, 1, signed),
        (3, -limit, limit, 1, cancel),
        # One or two affected positions, with both signs of the correction.
        (3, limit, limit, 3, dense),
        (3, limit, -limit, 3, signed),
        (3, -limit, limit, 3, lower),
        (3, -limit, 1 - limit, 3, dense),
        (3, 4096 * scale, -4096 * scale, scale, signed),
        (3, 4096 * scale + 1, -4096 * scale - 1, scale, dense),
        # Cross the slope bound for the unweighted count.
        (3, -(2**20), 2**39, 3, linear),
        (3, -(2**20) - 1, 2**39, 3, linear),
        (3, limit - 2, 1 - limit, 4, lower),
    )
