"""Exact integer totals with a second root just off the integer grid."""


def _test(r, q, t, op, yes, no):
    # With d = x - r the test polynomial is d * (q*d - t).
    return ("if", op, q, -2 * q * r - t, r * (q * r + t), yes, no)


def _power(base, exponent):
    if exponent == 1:
        return base
    left = exponent // 2
    return ("*", _power(base, left), _power(base, exponent - left))


def cases():
    n = 10**15
    x = "x"
    q = 10**6
    r = 10**12 - 1
    s = 700_000_000_000_003
    u = 333_333_333_333_331
    m = n // 2

    # Zero is the only sampled point. The other root is 10**-30.
    single = _test(0, 10**30, 1, ">", 43, -41)

    # Distinct roots with discriminant one despite near-limit coefficients.
    needle = _test(r, q, 1, "==", _power(x, 8), 0)

    # The left neighbor evaluates to +1, the right neighbor in the next
    # case evaluates to -1. The almost integral roots lie on opposite sides of r.
    inside = _test(r, q, 1 - q, "<=", ("-", 17, x), -4)
    outside = _test(r, q, q + 1, "<", ("-", 0, _power(x, 6)), x)

    # The integral root is the excluded endpoint. Only s-1 gets the flat fee.
    edge = _test(s, -2, 3, ">=", 1_000_000, ("+", 3, ("*", 2, x)))

    # Left and right windows overlap at s alone.
    left = _test(s, 2, -3, "<=", x, -2)
    right = _test(s, -2, -3, ">=", _power(x, 2), 3)
    overlap = ("*", left, right)

    # Only u is removed from the square sum.
    missing = _test(u, -9, 1, "!=", _power(x, 2), ("-", 0, _power(x, 8)))

    # The weighted differences telescope to 256*m**8 - n**8 = 0.
    # Nested exceptions at consecutive integers supply the entire answer.
    delta = ("-", _power(("+", x, 1), 8), _power(x, 8))
    weight = ("if", "<", 0, 1, -m, 255, -1)
    adjustments = _test(m, -3, -1, ">=", 11,
                        _test(m + 1, 3, -1, "<=", -4, 0))
    balance = ("+", ("*", weight, delta), adjustments)

    return (
        ("single", 1, single, -41),
        ("needle", n, needle, r**8),
        ("inside", n - 1, inside, -4 * (n - 1) + 21 - r),
        ("outside", n - 3, outside, (n - 3) * (n - 4) // 2 - (r + 1) - (r + 1)**6),
        ("edge", s, edge, s**2 - 1 + 1_000_000),
        ("overlap", n - 7, overlap, -6 * (n - 10) + 3 * (s - 1) + s**3 - 2 * (s + 1)**2),
        ("missing", n, missing, n * (n - 1) * (2 * n - 1) // 6 - u**2 - u**8),
        ("balance", n, balance, 7),
    )
