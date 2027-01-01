"""Long affine runs separated by a one-unit rounding change."""


def cases():
    limit = 10**15
    half = limit // 2
    count = (0, 0, 10**6, 0, 0, 0, 0, 0, 0, 0)
    cross = (0, 0, -79, 0, 10**6, -999999, 0, 0, 0, 0)
    mixed = (41, -5, 1, -7, 23, -51, 31, -10**6, 999999, -10**6)
    # These cubes cancel identically until y first departs from x or -x.
    minus = (0, 0, 0, 0, 0, 0, -333333, 999999, -999999, 333333)
    plus = (0, 0, 0, 0, 0, 0, 333333, 999999, 999999, 333333)

    # First changed index, linear slope, signed drift, divisor, final
    # length, overshoot at the first change, and pricing coefficients.
    profiles = (
        (2**19, 0, 2**20, 2**40, 2**20, 0, count),
        (2**19, 0, -2**20, 2**40, 2**20 + 1, 0, count),
        (half, 0, 1, limit, limit, 0, cross),
        (half, 0, -2, limit, limit, 0, mixed),
        (half, 1, 1, limit - 1, limit, 0, minus),
        (half, -1, -1, limit - 1, limit, 0, plus),
        # Exchanging axes gives one long exact line in the next reduction.
        (10**9, -1, 500000, half, limit, 0, mixed),
        # The normalized numerator jumps from d-5 to d+2.
        (2**32, 12345, -7, 7 * 2**32 + 3, limit, 2, mixed),
    )
    rows = []
    for cut, slope, drift, d, end, excess, c in profiles:
        # The normalized floor is zero up to but excluding cut.
        offset = d - abs(drift) * cut + excess
        b = offset if drift > 0 else d - 1 - offset
        a = slope * d + drift
        for n in (cut, cut + 1, end):
            rows.append((n, a, b, d, c))
    return tuple(rows)
