"""Constant negative floors at the smallest permitted intercept."""


def cases():
    m = 10**15

    # One below the exact multiple gives y = -2. At x = 0 the cost
    # is 7 + 5y - 11y^2 + 2y^3, or 7 - 10 - 44 - 16.
    below = (7, 0, 5, 0, 0, -11, 0, 0, 0, 2)

    # At the exact multiple y = -1, so (x-y)^3 runs from 1^3 to 256^3.
    exact = (0, 0, 0, 0, 0, 0, 1, -3, 3, -1)
    cubes = (256 * 257 // 2)**2

    # With unit denominator, 1 + s*(2x+1+y)^3 has y = -m.
    # Pairing x with m-1-x cancels the cubes and leaves one per index.
    s = 80000
    paired = (1+s, 6*s, 3*s, 12*s, 12*s, 3*s, 8*s, 12*s, 6*s, s)

    # m = 3q - 2 makes y = -q. In 500000*y*(x+y)^2 the shifted
    # indices run from -q to q, giving two copies of the square sum.
    q = (m + 2) // 3
    weighted = (0, 0, 0, 0, 0, 0, 0, 500000, 1000000, 500000)
    squares = q * (q + 1) * (2*q + 1) // 6

    return (
        ("below", (1, 0, -m, m-1, below), -63),
        ("exact", (256, 0, -m, m, exact), cubes),
        ("paired", (m, 0, -m, 1, paired), m),
        ("weighted", (2*q+1, 0, -m, 3, weighted), -1000000*q*squares),
    )
