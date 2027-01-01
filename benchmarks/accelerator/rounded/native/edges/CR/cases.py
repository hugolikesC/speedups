"""Each triple gives a cumulative total, its prefix and the rebased interval."""


def _shift(c, t):
    """Coefficients of P(u+t, y) in the original monomial order."""
    k, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
    return (
        k + t * (x + t * (xx + t * xxx)),
        x + t * (2 * xx + 3 * t * xxx),
        y + t * (xy + t * xxy),
        xx + 3 * t * xxx,
        xy + 2 * t * xxy,
        yy + t * xyy,
        xxx, xxy, xyy, yyy,
    )


def cases():
    limit = 10**15
    # Start, length, slope, intercept, divisor and prices before translation.
    intervals = (
        # Both short calls meet the inclusive endpoint bound.
        (8, 1, 1024, -4096, 1,
         (1, -3, 7, -11, 13, 17, 19, -23, 29, 1000000)),
        # The rebased numerator exceeds 4096 times the divisor by one.
        (3, 8, -5, 4096 * 13 + 16, 13,
         (999973, 0, -999991, 0, -3, 125, 1, 0, -17, -1999)),
        # Half slope at a negative remainder boundary, then just above half.
        (17, 31, 7, -120, 14,
         (40, 1, -35, 0, 50, -71, 0, 3, 24, 12)),
        (7, 64, 8, -56, 15,
         (5, 3, 7, -17, 5, 19, 13, 0, 0, 0)),
        # Opposite intercept limits for the short unweighted strip counter.
        (2**20, 2**20, 2**20, -(2**39), 1,
         (1000000, -1, -1000000, 0, 0, 0, 0, 0, 0, 0)),
        # Large residual products, then a large negative quotient.
        (1, limit - 1, limit, -limit, 618033988749895,
         (1, -2, 3, -4, 5, -6, 7, -8, 9, -10)),
        (2, limit - 2, -limit, limit, 3,
         (4, 7, 11, -13, 17, -19, 23, -29, 31, -1000000)),
        # The last 107 positions cross below -1 immediately after offset 53.
        (limit - 107, 107, -1, -54, limit,
         (0, 0, 5432, 0, 0, 1000000, 0, 0, 0, -1000000)),
    )
    out = []
    for t, length, a, b, d, c in intervals:
        out.append((t + length, a, b, d, c))
        out.append((t, a, b, d, c))
        out.append((length, a, b + a * t, d, _shift(c, t)))
    return tuple(out)
