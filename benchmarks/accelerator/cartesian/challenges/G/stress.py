"""Mixed products with repeated factors and signed coefficients."""


def _pair(xs, ys):
    return (tuple((x, 0, 0, 0) for x in xs),
            tuple((0, 0, 0, y) for y in ys))


def cases():
    x, y = ("col", 0, 0), ("col", 1, 3)
    xy, yx = ("*", x, y), ("*", y, x)

    # Four copies of one monomial. Three lie under the subtraction.
    yield "reordered", _pair((3, -1, 3), (2, -5)), (
        "-", xy, ("+", yx, ("+", xy, yx))
    )

    # The third table multiplies the total even though no field reads it.
    tables = _pair((-2, 1), (3, 3, -1)) + (((7, 2, 0, 0),) * 2,)
    yield "opposites", tables, ("*", ("-", x, y), ("-", y, x))

    # Squaring one field or the other produces different moments of a row.
    v = ("col", 0, 1)
    tables = (((2, -1, 0, 0), (-1, 3, 0, 0), (2, -1, 0, 0)),
              ((0, 0, 0, -3), (0, 0, 0, 1)))
    first = ("*", ("*", x, x), ("*", v, y))
    second = ("*", xy, ("*", v, v))
    third = ("*", ("*", y, v), ("*", x, x))
    yield "exponents", tables, ("+", ("-", first, second), third)

    # Two independent slots deliberately refer to the same physical tuple.
    points = ((1, 0, 2, 0), (-3, 0, 4, 0), (1, 0, 2, 0))
    a, b = ("col", 0, 0), ("col", 0, 2)
    c, d = ("col", 1, 0), ("col", 1, 2)
    left = ("-", ("*", a, d), ("*", b, c))
    right = ("-", ("*", d, a), ("*", c, b))
    yield "determinant", (points, points), ("*", left, right)

    # A coefficient reaches zero, then a later subtraction revives it.
    canceled = ("+", ("*", -7, xy), ("*", ("*", y, 7), x))
    revived = ("-", canceled, ("*", y, ("*", -3, x)))
    yield "revived", _pair((-4, 0, 2), (5, -1)), ("-", revived, ("-", 5, -2))

    diff = ("-", x, y)
    cube = ("*", ("*", diff, diff), diff)
    first = ("-", ("*", x, ("*", x, x)), ("*", ("*", 3, x), xy))
    last = ("-", ("*", ("*", 3, yx), y), ("*", ("*", y, y), y))
    yield "cube", _pair((-1000000, 19), (-2, 999999)), ("-", cube, ("+", first, last))

    # A signed third field survives cancellation of two very large products.
    m = 1000000
    tables = _pair((m, 1 - m), (-m, m - 2)) + (
        ((0, -1, 0, 0), (0, 2, 0, 0), (0, 1, 0, 0)),
    )
    big = ("*", ("*", m, x), ("*", m, y))
    yield "residue", tables, ("-", ("+", big, ("col", 2, 1)), ("*", yx, ("*", m, m)))

    # Five forward differences and three reversed ones give a negative eighth power.
    tables = tuple(((s, 0, 0, 0), (-s, 0, 0, 0)) for s in (2, 3, 5, 7, 7, 5, 3, 2))
    a, b, c, d, e, f, g, h = (("col", i, 0) for i in range(8))
    p = ("*", ("*", a, b), ("*", c, d))
    q = ("*", ("*", h, g), ("*", f, e))
    forward, reverse = ("-", p, q), ("-", q, p)
    expr = forward
    for factor in (reverse, forward, reverse, forward, reverse, forward, forward):
        expr = ("*", expr, factor)
    yield "binomial", tables, expr
