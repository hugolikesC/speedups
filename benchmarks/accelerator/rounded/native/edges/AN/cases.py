"""A single residual step superimposed on a flat or steep integer line."""


def cases():
    limit = 10**15
    cutoff = 1 << 20
    wide = 1 << 32
    unit = 10**6
    count = (0, 0, -unit, 0, 0, 0, 0, 0, 0, 0)
    linear = (0, 0, 3, 0, -unit, unit, 0, 0, 0, 0)
    cubic = (0, 0, 0, 0, 0, 0, 0, unit, -unit, unit)
    mixed = (-11, 23, -97, 31, unit, -unit, -7, -unit, unit, -unit)

    # Each row gives n, d, integer slope, intercept, residual slope,
    # change index, remainder at the change, and price coefficients.
    rows = (
        (8, limit, 0, -1, 1, 1, 0, mixed),
        (8, 11, (limit - 1) // 11, -1, 1, 7, 0, mixed),
        (9, 13, -((limit - 1) // 13), 1, 1, 1, 0, cubic),
        (cutoff, cutoff, 0, 0, 1, 1, 0, count),
        (cutoff + 1, cutoff + 1, 0, -1, 1, cutoff, 0, count),
        (limit, limit, 0, -1, 1, 1, 0, mixed),
        (limit, limit, 0, 0, 1, limit - 1, 0, cubic),
        (limit, limit, 0, -1, 1, limit // 2, 0, linear),
        (limit // 3, limit - 1, 0, -1, 3, limit // 6, 2, mixed),
        (wide, 5*wide + 1, 45000, -45000, 5, wide - 2, 1, cubic),
        (cutoff + 1, cutoff + 1, -900000000, 200, 1, cutoff // 2, 0, mixed),
        (1537, 4611, 1, -1, 3, 1000, 2, mixed),
    )
    result = []
    for n, d, p, q, r, k, offset, price in rows:
        # y = p*x + q plus or minus the indicator of x >= k.
        s = d - r*k + offset
        result.append((n, p*d + r, q*d + s, d, price))
        result.append((n, p*d - r, q*d + d - 1 - s, d, price))
    return tuple(result)
