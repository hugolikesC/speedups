"""Differences inside products, from exact identities to cancelling totals."""


def cases():
    x, y, z = ("col", 0, 0), ("col", 1, 1), ("col", 2, 2)
    first = ((-3, 9, 1, 0), (4, 7, 0, -8), (-3, 9, 1, 0))
    second = ((4, 7, 1, 0), (3, -2, 1, 9))

    diff = ("-", ("*", x, y), ("*", y, x))
    yield "commute", (first, second), ("*", diff, ("-", y, x))

    third = ((0, 1, 2, 0), (9, 0, -1, 3), (0, 0, 0, 0), (5, 6, 7, 8))
    diff = ("-", ("*", x, ("+", y, z)), ("+", ("*", x, y), ("*", z, x)))
    yield "distributed", (first, second, third, second), ("+", ("*", z, diff), y)

    b, c = ("col", 0, 1), ("col", 0, 2)
    rows = ((2, 5, -10, 0), (-1, 4, 0, 0), (2, 5, -10, 0))
    diff = ("-", ("-", x, ("-", b, c)), ("-", ("+", x, c), b))
    yield "signs", (rows,), ("-", ("*", diff, ("+", x, b)), ("*", x, b))

    # The quadratic terms cancel but the difference is exactly one.
    rows = ((1_000_000, -999_999, 0, 0), (-1_000_000, 11, 0, 0))
    xx = ("*", x, x)
    diff = ("-", ("*", ("+", x, b), ("-", x, b)),
            ("-", ("-", xx, ("*", b, b)), 1))
    yield "residue", (rows,), ("*", ("*", xx, xx), diff)

    # Two tables with identical column marginals but different pairings.
    diff = ("-", ("+", ("*", 2, x), 3), b)
    expr = ("*", diff, ("-", x, 1))
    aligned = ((-2, -1, 0, 0), (0, 3, 0, 0), (4, 11, 0, 0))
    shifted = ((-2, -1, 0, 0), (0, 11, 0, 0), (4, 3, 0, 0))
    yield "aligned", (aligned,), expr
    yield "shifted", (shifted,), expr

    # Equal physical tables still allow independent row choices.
    rows = ((1, 8, 0, 0), (3, 9, 0, 0))
    t = ("col", 1, 0)
    diff = ("-", ("*", ("+", x, 1), ("+", x, 1)),
            ("+", ("*", t, t), ("+", ("*", 2, t), 1)))
    yield "marginals", (rows, rows), ("*", x, diff)

    # Seven binomials in opposite orders. The two expansions have 128
    # terms apiece, even though subtraction removes every coefficient.
    tables = tuple(((i + 2, 3, 0, 0), (-i - 4, 1, 0, 0)) for i in range(7))
    tables += (((0, 0, 0, 1_000_000), (0, 0, 0, -999_999)),)
    left = ("+", ("col", 0, 0), ("col", 0, 1))
    right = ("+", ("col", 0, 1), ("col", 0, 0))
    for i in range(1, 7):
        a, b = ("col", i, 0), ("col", i, 1)
        left = ("*", left, ("+", a, b))
        right = ("*", ("+", b, a), right)
    value = ("col", 7, 3)
    square = ("*", value, value)
    fourth = ("*", square, square)
    power = ("*", ("*", fourth, fourth), square)
    for _ in range(26):
        power = ("*", power, value)
    yield "limit", tables, ("*", power, ("-", left, right))
