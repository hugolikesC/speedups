"""Place every initial numerator one unit below a negative multiple."""


def cases():
    mixed = (11, -7, 3, -5, 13, -19, 23, -29, 31, -37)
    wide = (10**6, -10**6) * 5
    cube = (0,) * 9 + (1,)
    linear = (0, 0, -10**6) + (0,) * 7
    square = (0, 0, -3, 0, 5, -7, 0, 0, 0, 0)
    size = 1 << 20
    limit = 10**15

    # Rows contain n, slope, multiple, divisor and coefficients.
    rows = (
        # Short sums and the inclusive endpoint of the direct path.
        (0, -1, 2, 11, mixed),
        (1, 0, 2, 11, cube),
        (8, 1, 3, 7, mixed),
        (8, -1, 4095, 8, wide),
        (8, -1, 4096, 8, wide),
        (9, -1, 4095, 8, wide),
        # End before, on and after the first exact negative quotient.
        (10, -1, 2, 11, cube),
        (11, -1, 2, 11, cube),
        (12, -1, 2, 11, cube),
        # Residual slopes on both sides of the half-divisor tie.
        (25, -7, 4, 12, mixed),
        (25, -6, 4, 12, mixed),
        (25, -5, 4, 12, mixed),
        (33, 17, 9, 12, square),
        (33, 18, 9, 12, square),
        (33, 19, 9, 12, square),
        # Straddle the thresholds for the unweighted reduction.
        (size, -size, (1 << 39) - 1, 1, linear),
        (size, size, 1, (1 << 39) - 1, linear),
        (size + 1, size, 1, (1 << 39) - 1, linear),
        (size, -size - 1, 1, (1 << 39) - 1, linear),
        (size, -size, 1, 1 << 39, linear),
        # Wide heights, nearly integral slopes and extreme signed terms.
        (limit, -1, 1, limit - 1, cube),
        (limit, limit // 2, 1, limit - 1, wide),
        (limit, -limit, (limit - 1) // 3, 3, mixed),
        (limit, 498454011879264, 1, 806515533049393, wide),
    )
    return tuple((n, a, -k * d - 1, d, c) for n, a, k, d, c in rows)
