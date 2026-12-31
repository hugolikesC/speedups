"""Exact sums for long ranges followed by very short loops."""


def _power(base, exponent):
    result = base
    for _ in range(1, exponent):
        result = ("*", result, base)
    return result


def _sixth(n):
    # Sum of sixth powers from 1 through n.
    return n * (n + 1) * (2*n + 1) * (3*n**4 + 6*n**3 - 3*n + 1) // 42


def _examples(scale=None):
    # The checker can replace the single long bound in each example.
    def large(n):
        return n if scale is None else scale

    a, b, c, d, e = (("var", i) for i in range(5))

    # The only value of b is zero. Consecutive eighth powers telescope.
    n = large(10**15)
    telescope = (
        "unit telescope",
        ((n,), (1, 0)),
        ("-", _power(("+", ("+", a, b), 1), 8), _power(a, 8)),
        n**8,
    )

    # The two multipliers are -1000000 and 999999. Their sum is -1.
    n = large(10**12 + 39)
    seventh = n**2 * (n + 1)**2 * (3*n**4 + 6*n**3 - n**2 - 4*n + 2) // 24
    multiplier = ("-", ("*", -1000000, ("-", 1, ("*", 2, b))), b)
    imbalance = (
        "two-row imbalance",
        ((n,), (2, 0)),
        ("*", multiplier, _power(("+", a, 1), 7)),
        -seventh,
    )

    # The four prefixes 000, 100, 110 and 111 give offsets 0, 1, 3 and 7.
    # Summing over e kills the fourth power and leaves two per value of d.
    n = large(10**14 + 7)
    fourth = _power(("-", ("*", 2, d), 7), 4)
    residue = (
        "three-row residue",
        ((2,), (1, 1), (1, 0, 1), (n, 1, 2, 4), (3, 0, 0, 0, 0)),
        ("+", ("*", ("-", e, 1), fourth), ("-", ("*", e, e), 1)),
        8*n + 22,
    )

    # The first a odd numbers sum to a squared. For a=0 the long loop
    # contributes nothing. The remaining stops exceed the literal limit.
    n = large(10**15)
    shifted = (
        "shifted sixth powers",
        ((3,), (n, 8), (0, 1, 0)),
        ("*", _power(("+", b, 1), 6), ("+", ("*", 2, c), 1)),
        _sixth(n + 8) + 4*_sixth(n + 16),
    )

    # For b=0,1,2 the sums of b-c-d over the inner two loops are 0,1,3.
    n = large(10**13 + 314)
    fifth = n**2 * (n + 1)**2 * (2*n**2 + 2*n - 1) // 12
    triangular = (
        "triangular tail",
        ((n,), (3, 0), (0, 0, 1), (0, 0, 1, 1)),
        ("*", _power(("+", a, 1), 5), ("-", ("-", b, c), d)),
        4*fifth,
    )

    # Each c contributes f(c) = 2(c+1)^3 + (c+2)^3 before the outer signs.
    # The four signed prefix sums leave f(n+2) - f(n).
    n = large(10**15 - 1)
    signs = ("*", ("-", ("*", 2, a), 1), ("-", ("*", 2, b), 1))
    base = ("+", ("+", c, 1), ("-", d, e))
    boundary = (
        "signed prefix boundary",
        ((2,), (2, 0), (n, 1, 2), (2, 0, 0, 0), (1, 0, 0, 0, 1)),
        ("*", signs, _power(base, 3)),
        18*n**2 + 84*n + 108,
    )

    # The third stop is eight times b, but b can only be zero.
    hidden = (
        "hidden empty tail",
        ((large(10**12),), (1, 0), (0, 0, 8)),
        -1000000,
        0,
    )

    # The nine interior positions are roots. The endpoints give -9! and 9!.
    product = ("-", a, 1)
    for root in range(2, 10):
        product = ("*", product, ("-", a, root))
    endpoints = ("opposite endpoints", ((11,),), product, 0)

    return telescope, imbalance, residue, shifted, triangular, boundary, hidden, endpoints


def cases():
    return _examples()
