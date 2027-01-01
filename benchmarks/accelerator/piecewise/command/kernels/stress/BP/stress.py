"""Cancellation in adjustments applied before a polynomial volume factor."""


def _square(t):
    return ("*", t, t)


def _cube(t):
    return ("*", _square(t), t)


def cases():
    x = "x"
    xx = _square(x)
    cube = _cube(x)
    fourth = _square(xx)
    fifth = ("*", fourth, x)

    # The fourth powers differ by 8*x^3 + 8*x. The credit removes the cubic.
    left = _square(_square(("+", x, 1)))
    right = _square(_square(("-", x, 1)))
    slope = ("+", ("-", left, right), ("*", -8, cube))
    rebate = ("*", slope, ("-", fourth, 11))

    # Two differently grouped fifth-degree estimates agree outside the
    # adjustment window. Even their leading coefficients exceed 64 bits.
    h = _square(1000000)
    quote = ("*", _square(h), fifth)
    reverse = ("*", ("*", h, cube), ("*", ("-", 0, h), xx))
    change = ("if", "<=", 1, -160000, 1500000000, ("-", 7, xx), 0)
    revision = ("*", ("+", ("+", quote, change), reverse), ("+", cube, 5))

    # The symmetric cubes leave 2*h^3 + 6*h*x^2. Removing both terms
    # with a slightly smaller fixed deduction leaves a constant of 11.
    pair = ("+", _cube(("+", x, h)), _cube(("-", h, x)))
    fixed = ("-", ("*", 2, _cube(h)), 11)
    balance = ("-", ("-", pair, ("*", ("*", 6, h), xx)), fixed)
    reserve = ("*", balance, ("-", fifth, x))

    # Inclusive and strict schedules disagree at exactly two days.
    # Only there does the product retain its eighth-degree term.
    n = 10**15
    centre = n - 3
    rule = (1, -2 * centre, centre * centre - 4)
    charge = ("if", "<=", *rule, fourth, xx)
    credit = ("if", "<", *rule, ("-", 3, fourth), ("-", 3, xx))
    cutoff = ("*", ("+", charge, credit), ("-", fourth, cube))

    return (("rebate", 17, rebate), ("revision", 200000, revision),
            ("reserve", 10**12 + 137, reserve), ("cutoff", n, cutoff))
