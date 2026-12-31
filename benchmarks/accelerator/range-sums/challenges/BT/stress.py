"""Paired exact sums with unchanged degree and different coefficients."""

from math import comb


def _product(first, *rest):
    for term in rest:
        first = ("*", first, term)
    return first


def _falling_five(t):
    return _product(t, ("-", t, 1), ("-", t, 2), ("-", t, 3), ("-", t, 4))


def _eighth_sum(m):
    # Eighth powers from 1 through m.
    return (10*m**9 + 45*m**8 + 60*m**7 - 42*m**5 + 20*m**3 - 3*m) // 90


def _seventh_sum(m):
    return (3*m**8 + 12*m**7 + 14*m**6 - 7*m**4 + 2*m**2) // 24


def cases():
    x, y, z, u, v = (("var", i) for i in range(5))
    result = []

    # The central ninth powers cancel by reflection. Every positive
    # distance contributes its eighth power twice.
    middle = 500000 * 1000000
    center = ("-", x, ("*", 500000, 1000000))
    even = _product(*([center] * 8))
    bounds = ((2 * middle + 1,),)
    for label, a, b in (("center-unit", 999999, 1),
                        ("center-negative", -1000000, -999983)):
        expr = ("*", even, ("+", ("*", a, center), b))
        result.append((label, bounds, expr, 2 * b * _eighth_sum(middle)))

    # For fixed x the seventh-power differences telescope to (slope*x)**7.
    n = 10**15
    step = ("-", _product(*([("+", y, 1)] * 7)), _product(*([y] * 7)))
    expr = ("*", ("-", ("*", 1000000, x), 999983), step)
    unit = 1000000 * _eighth_sum(n - 1) - 999983 * _seventh_sum(n - 1)
    for label, slope in (("slope-one", 1), ("slope-eight", 8)):
        result.append((label, ((n,), (0, slope)), expr, slope**7 * unit))

    # The six gaps of a weakly descending chain sum to n-1. Each gap
    # contributes the same falling fifth moment, 5! times C(n+4,10).
    n = 10**12 + 17
    bounds = ((n,), (1, 1), (1, 0, 1), (1, 0, 0, 1), (1, 0, 0, 0, 1))
    gap = _falling_five(("-", x, y))
    last = _falling_five(v)
    for label, a in (("gaps-cancel", 1000000), ("gaps-residual", 999999)):
        expr = ("-", ("*", a, gap), ("*", 1000000, last))
        expected = (a - 1000000) * 120 * comb(n + 4, 10)
        result.append((label, bounds, expr, expected))

    # Only x=2,y=1 can reach z. With multiplier 1 only z=0 exists,
    # leaving u empty. With 2 the surviving z=1 gives eight u values.
    expr = _product(x, y, z, ("+", u, 1), ("-", v, 12))
    for label, multiplier in (("prefix-empty", 1), ("prefix-live", 2)):
        bounds = ((3,), (0, 1), (0, 0, multiplier), (0, 0, 0, 8), (1, 1, 3, 6, 2))
        # Sum (u+1)(12+2u)(2u-13) over u=0..7 in the live case.
        expected = 0 if multiplier == 1 else 4*784 + 2*140 - 158*28 - 156*8
        result.append((label, bounds, expr, expected))

    return tuple(result)
