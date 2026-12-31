"""Cancellation tests for exact sums over nested integer ranges."""

from math import comb


def _power(factor, exponent):
    product = factor
    for _ in range(1, exponent):
        product = ("*", product, factor)
    return product


def cases():
    x, y, z, w, v = (("var", i) for i in range(5))
    gap = ("-", x, y)

    # Swapping x and y leaves the other three ranges and both squares
    # unchanged. Even the empty suffix at the origin has a partner.
    n = 10**12
    weight = (
        "*",
        _power(("+", ("-", ("*", 2, z), w), 1), 2),
        _power(("+", v, 1), 2),
    )
    swap = (
        "symmetric tail",
        ((n,), (n, 0), (2, 0, 0), (1, 0, 0, 1), (0, 1, 1, 1, 1)),
        ("*", gap, weight),
        0,
    )

    # The square cancels by transposition. The last column contributes
    # the negative seventh powers of 1 through n.
    n = 10**15 - 1
    triangle = n * (n + 1) // 2
    seventh = triangle**2 * (6 * triangle**2 - 4 * triangle + 1) // 3
    fringe = (
        "extra column",
        ((n,), (n + 1, 0)),
        _power(gap, 7),
        -seventh,
    )

    # For fixed x and z the two y positions x-r and x+r cancel their
    # odd powers. The remaining charge is minus one per visited point.
    n = 10**14 + 22
    odd = ("*", _power(("-", y, x), 5), _power(("-", z, x), 2))
    reflection = (
        "moving midpoint",
        ((n,), (1, 2), (0, 1, 0)),
        ("-", odd, 1),
        -(n * (n - 1) * (4 * n + 1) // 6),
    )

    # Each descending quadruple has five exchangeable positive spacings
    # from -1 through n. Their sum is n+1. The middle spacing therefore
    # contributes C(n,4)*(n+1)/5 over all quadruples.
    n = 10**15
    contrast = ("-", _power(gap, 6), _power(("-", z, w), 6))
    spacings = (
        "exchangeable spacings",
        ((n,), (0, 1), (0, 0, 1), (0, 0, 0, 1)),
        ("+", contrast, ("-", y, z)),
        comb(n + 1, 5),
    )

    # (x+z)(y+z) equals xy+z(x+y+z). The surviving squared gap is
    # repeated 8(x+y) times. Complementing both indices pairs x+y with
    # 2(n-1)-(x+y) without changing the squared gap.
    n = 10**15 - 28
    factored = ("*", ("+", x, z), ("+", y, z))
    expanded = ("+", ("*", x, y), ("*", z, ("+", x, ("+", y, z))))
    hidden_zero = ("*", ("-", factored, expanded), _power(("-", z, x), 5))
    squared_sum = n**2 * (n**2 - 1) // 6
    identity = (
        "mixed product identity",
        ((n,), (n, 0), (0, 8, 8)),
        ("+", hidden_zero, _power(gap, 2)),
        8 * (n - 1) * squared_sum,
    )

    # The two selectors give four signed rectangles. Only z=n+1, w=n
    # survives, with weight -1 times the value 1^4+1.
    n = 10**15 - 1
    sign = ("*", ("-", 1, ("*", 2, x)), ("-", ("*", 2, y), 1))
    corner = (
        "one surviving corner",
        ((2,), (2, 0), (n + 1, 1, 0), (n, 0, 1, 0)),
        ("*", sign, ("+", _power(("-", z, w), 4), 1)),
        -2,
    )

    # The second loop forces y=0. This makes the third stop zero, so
    # neither large range following it can contribute even a constant.
    n = 10**15
    empty = (
        "forced empty interior",
        ((n,), (1, 0), (0, 0, 8), (n, 8, 8, 8), (n, 0, 0, 0, 8)),
        ("-", _power(("-", v, x), 5), 1000000),
        0,
    )

    # The first s odd numbers sum to s^2. Pairing (x,y) with (y,x)
    # leaves -(x-y)^4 * (2+8(x+y)) per point on average. Complementing
    # both coordinates replaces x+y in that sum by its mean m-1.
    m = 7
    fourth_sum = m**2 * (m**2 - 1) * (2 * m**2 - 3) // 30
    asymmetric = (
        "broken transposition",
        ((m,), (m, 0), (1, 3, 5)),
        ("*", _power(gap, 3), ("+", ("*", 2, z), 1)),
        -(2 + 8 * (m - 1)) * fourth_sum,
    )
    return swap, fringe, reflection, spacings, identity, corner, empty, asymmetric
