"""Symmetric quadratic roots on a half-open, nonnegative domain."""


def _eighth(base):
    for _ in range(3):
        base = ("*", base, base)
    return base


def cases():
    n = 10**15
    limit = 10**30
    last = n - 1
    odd = ("+", ("*", 2, "x"), 1)

    # The two inequalities overlap only at r, despite the absence of
    # an integer root for either polynomial.
    r = n - 3
    above = ("if", ">", 1, 0, 1 - r*r, ("-", "x", 7), 0)
    below = ("if", "<", 1, 0, -r*r - 1, ("*", "x", "x"), 0)

    # At one, the polynomial values are +1 and -1 respectively.
    rate = _eighth(("+", "x", 2))
    first = ("if", ">=", limit, 0, 1 - limit, rate, 0)
    second = ("if", ">=", limit - 1, 0, -limit, rate, 0)

    length = n - 33
    u = n // 3
    v = 2 * u
    bands = ("if", "<=", -1, 0, u*u, ("if", "<=", 1, 0, -v*v, odd, -11), 3)
    return (
        ("origin", 1, ("if", "<", limit, 0, -1, -17, 29), -17),
        ("mirror", 13, ("if", "!=", -1, 0, 25, "x", ("*", -5, "x")), 48),
        ("excluded", n, ("if", "==", 1, 0, -limit, 17, -2), -2*n),
        ("last", n, ("if", "==", -1, 0, last*last, _eighth("x"), -3),
         last**8 - 3*last),
        ("half", n - 2, ("if", "!=", 4, 0, -last*last, odd, -1), (n - 2)**2),
        ("sliver", n - 1, ("*", above, below), (r - 7)*r*r),
        ("cancel", n - 17, ("-", first, second), 3**8),
        ("bands", length, bands, 3*u + (v + 1)**2 - u*u - 11*(length - v - 1)),
    )
