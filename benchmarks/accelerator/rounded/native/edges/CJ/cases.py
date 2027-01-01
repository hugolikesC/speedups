"""Mixed charges whose last position lands exactly on a whole unit."""


def cases():
    limit = 10**15
    scale = 10**6
    dense = (scale, -999989, 999983, -scale, 999979,
             -999961, 999953, -scale, 999931, -999917)
    mixed = (0, 0, 0, 0, -scale, 0, 0, 999983, -999979, 0)
    linear_strip = (0, 0, 999983, 0, -scale, 999979, 0, 0, 0, 0)

    # For the positive slope y=x until the final point, then y=x+1.
    # The reflected example has y=-x-1 for x>0, including the last tie.
    out = [
        (limit, limit, 0, limit - 1, (0, 0, 0, 0, 0, 0, 0, scale, -scale, 0)),
        (limit, -limit, 0, limit - 1, (0, 0, 0, 0, scale, 0, 0, scale, scale, 0)),
    ]

    # Align the last numerator with either neighboring multiple of d.
    # Negating both line parameters preserves the tie but reverses the slope.
    for n, a, d, upper, coefficients in (
        # Tiny residual heights, including zero after reflection.
        (limit // 2 + 1, limit - 2, limit, 1, dense),
        (limit, limit - 1, limit, 1, mixed),
        (limit - 3, 1, limit - 4, 0, linear_strip),
        # Cross 2**64 by adding the intercept or by multiplication alone.
        (2**49, 2**15, 2**49, 1, dense),
        (2**49 + 1, 2**15, 2**48, 0, mixed),
        (2**49, 2**15 - 1, 2**49, 1, linear_strip),
        # Remainders immediately beside and exactly at half the divisor.
        (limit, limit // 2 - 1, limit, 0, dense),
        (limit, limit // 2, limit, 0, mixed),
        (limit - 1, limit - 1, 2, 0, dense),
        # Long chains of reductions and a large affine quotient.
        (limit - 89, 552793970088475, 894439432379146, 1, dense),
        (2**48 + 19, limit - 11, 999983, 0, mixed),
    ):
        b = upper * d - (a * (n - 1)) % d
        out.append((n, a, b, d, coefficients))
        out.append((n, -a, -b, d, coefficients))
    return tuple(out)
