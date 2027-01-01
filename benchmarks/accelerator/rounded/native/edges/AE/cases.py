"""Extreme signed slopes for exact rounded totals."""


def cases():
    m, k, cut = 10**15, 10**6, 1 << 20
    low = (-k,) * 10
    mixed = (k, -k, -k, k, k, -k, -k, k, -k, k)
    linear = (0, 0, -k, 0, 0, 0, 0, 0, 0, 0)
    square = (0, 0, 0, 0, -k, k, 0, 0, 0, 0)
    cube = (0,) * 9 + (-k,)
    edge = 8 * m // 4096
    return (
        (0, -m, -m, 1, low),
        (1, -m, -m, 1, low),
        (2, -m, -m, 1, cube),
        (8, -m, m, 1, mixed),
        (9, m, -m, 1, mixed),
        # At 96 the sum crosses the register limit. At 97 the slope
        # term alone crosses it before the intercept is added.
        (95, -m, -m, 1, linear),
        (96, -m, -m, 1, linear),
        (97, -m, -m, 1, linear),
        (cut - 1, -m, 1 - m, 1, mixed),
        (cut, -m, -m, 1, square),
        (cut + 1, -m, -m, 1, square),
        (m, -m, -m, 1, low),
        (m, m, m, 1, low),
        (m, 1 - m, -m, 1, cube),
        (m - 1, m, -m, 1, mixed),
        # Lower limits of the small unweighted path.
        (cut, -cut, -(1 << 39), 1, linear),
        # The last height is exactly -4096, then just below it.
        (8, -m, -m, edge, low),
        (8, -m, -m, edge - 1, low),
        # Halfway remainders, reversed strips and large divisors.
        (m, 1 - m, 1 - m, 2, mixed),
        (m, -m, -m, 3, low),
        (m, m, -m, 3, mixed),
        (m, -m, -m, m - 1, cube),
        (m, 1 - m, -1, m, square),
        (m, -m, 1 - m, 618033988749895, mixed),
    )
