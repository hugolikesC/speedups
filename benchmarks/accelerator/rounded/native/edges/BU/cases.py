"""Signed slopes close to a half with negative final floor values."""


def cases():
    limit = 10**15
    large = (1_000_000, 1_000_000, -1_000_000, 1_000_000, -1_000_000,
             1_000_000, 1_000_000, -1_000_000, 1_000_000, -1_000_000)
    linear = (0, 0, -1_000_000, 0, 0, 0, 0, 0, 0, 0)
    quadratic = (7, 0, 31, -1, 11, -13, 0, 0, 0, 0)
    # (2*x + 4*y + 3)**3 cancels in consecutive pairs at y = (-x-1)//2.
    cube = (27, 54, 108, 36, 144, 144, 8, 48, 96, 64)
    mixed = (0, -37, 53, -5, 7, -11, 13, -17, 19, -23)
    out = []

    for sign in (-1, 1):
        for step in (-1, 0, 1):
            # Move the lower endpoint across the direct loop's cutoff.
            d = 200_000_000_000
            a = sign * (d // 2 + step)
            b = -4096 * d - min(7 * a, 0) + step
            out.append((8, a, b, d, large))

            # Straddle the small unweighted calculation's slope bound.
            a = sign * (2**20 + step)
            n = 2**20 if sign < 0 else 2**19
            out.append((n, a, -sign * 2**39, 2**21, linear))

    # The last numerator is exactly a*d or one unit lower.
    for step in (-1, 0, 1):
        a = -(limit // 2 + step)
        out.append((limit, a, a, limit, cube))
        out.append((limit, a, a - 1, limit, mixed))

    # Neither nearest slope on an odd denominator is exactly half.
    for side in (-1, 1):
        d = 199_999_999_999_999
        a = (d + side) // 2
        out.append((9, a, -8 * a - d, d, quadratic))

        d = 1_000_003
        a = (d + side) // 2
        m = (limit - 1) // a
        out.append((m + 1, a, -m * a - 1, d, mixed))

        d = limit - 1
        a = -((d + side) // 2)
        out.append((limit, a, limit, d, large))

    return tuple(out)
