"""Flat rate products near the last billable index."""


def cases():
    n = 10**15
    r = n - 1
    # n*x*(x-r)+1 is negative only at 1 through r-1. The square vanishes
    # only at r. The two terms near 10**45 cancel there, leaving +1.
    residual = (
        "*",
        ("if", "<", n, -n * r, 1, 3, -5),
        ("if", "==", 1, -2 * r, r * r, 7, -2),
    )
    first = 10 - 6 * (n - 2) - 35

    # (x-h)*(n-x) selects the last half. Both tests vanish at excluded n.
    # The common multiplier cancels across halves. Only (x-r)^2-1 at r
    # earns the extra unit, since the zero at r-1 fails the strict test.
    h = n // 2
    balanced = (
        "*",
        ("if", ">=", -1, h + n, -h * n, 999983, -999983),
        ("if", "<", 1, -2 * r, r * r - 1, 1000000, 999999),
    )
    second = 999983 * (1000000 - 999999)

    m = 10**12
    last = m - 1
    scale = 10**6
    # Shifting the scaled products by one includes both integer endpoints.
    # The selected windows are [last-4,last-1] and [last-2,last].
    a, b, c = last - 4, last - 1, last - 2
    overlap = (
        "*",
        ("if", "<", scale, -scale * (a + b), scale * a * b - 1, -8, 3),
        ("if", ">", -scale, scale * (c + last), 1 - scale * c * last, 13, -5),
    )
    # Neither, first alone, both, second alone.
    third = -15 * (m - 5) + 2 * 40 - 2 * 104 + 39

    return (("residual", n, residual, first),
            ("balanced", n, balanced, second),
            ("overlap", m, overlap, third))
