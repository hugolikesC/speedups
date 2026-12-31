"""Signed cost changes around exact and nearly integral thresholds."""


def cases():
    horizon = 10**15
    limit = 10**30
    x = "x"
    square = ("*", x, x)
    fourth = ("*", square, square)

    # Positive slope, last accepted index u. The residual there is -1.
    u = horizon - 2
    above = ("if", "<", 0, horizon, -horizon * u - 1,
             ("-", ("*", 3, x), 2), ("-", 1000000, x))
    above_total = 3 * u * (u + 1) // 2 - 2 * (u + 1) + 1000000 - (u + 1)

    # Negative slope, last rejected index v. Only three indices follow.
    v = horizon - 5
    downward = ("if", "<=", 0, -horizon, horizon * v + 1,
                ("*", ("-", 29, x), x), -13)
    down_total = -13 * (v + 1) + sum((29 - k) * k for k in (v + 1, v + 2, v + 3))

    # The two strict inequalities isolate one integer between nearby roots.
    point = horizon // 2 - 13
    left_slope, right_slope = 2 * horizon - 3, 2 * horizon
    narrow = ("*",
              ("if", ">", 0, left_slope, 1 - left_slope * point, fourth, 0),
              ("if", ">", 0, -right_slope, 1 + right_slope * point, fourth, 0))

    # The two exact quadratic roots have opposite charges.
    r = horizon - 3
    adjacent = ("if", "==", 1, -(2 * r + 1), r * (r + 1),
                ("if", ">=", 0, -horizon, horizon * r, square, ("-", 0, square)),
                0)

    # A strictly negative quadratic with a peak of -1.
    peak = horizon - 8
    nowhere = ("if", "!=", -1, 2 * peak, -peak * peak - 1,
               ("-", 3, x), 999999)
    length = horizon - 4

    # Three rate bands. Both exact crossings belong to the middle band.
    n = horizon - 5
    lo, hi = horizon // 3, 2 * horizon // 3
    rising, falling = 2 * horizon + 1, horizon + 7
    bands = ("if", ">=", 0, -falling, falling * hi,
             ("if", "<", 0, rising, -rising * lo, ("*", -3, x), ("+", x, 7)),
             ("*", -2, x))
    before = lo * (lo - 1) // 2
    through = hi * (hi + 1) // 2
    after = n * (n - 1) // 2 - through
    band_total = -3 * before + (through - before) + 7 * (hi - lo + 1) - 2 * after

    return (
        ("single", 1, ("if", "<=", 0, -limit, 0, ("-", -37, x), 79), -37),
        ("straddle", 4,
         ("+", ("if", "<", 0, limit - 1, -limit, 4, -2),
          ("if", ">=", 0, -limit, limit - 1, 5, 1)), 12),
        ("beyond", horizon, above, above_total),
        ("descending", horizon - 1, downward, down_total),
        ("pinpoint", horizon - 9, narrow, point**8),
        ("adjacent", horizon, adjacent, -2 * r - 1),
        ("nowhere", length, nowhere, 3 * length - length * (length - 1) // 2),
        ("bands", n, bands, band_total),
    )
