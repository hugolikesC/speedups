"""Cancellation removes dependencies while physical row choices remain."""


def _rows(*values):
    return tuple((value, 0, 0, 0) for value in values)


def cases():
    x, y, z = (("col", i, 0) for i in range(3))
    limit = 1_000_000
    copies = _rows(limit, limit, limit)
    live = _rows(7, -2)

    yield "masked", (copies, live), ("+", ("*", 0, x), y)
    yield "empty", ((), live), ("-", y, ("*", x, 0))

    cross = ("-", ("*", x, y), ("*", y, x))
    yield "constant", (live, copies), ("+", cross, 7)

    # Distributing the first product removes x but leaves a signed product.
    split = ("-", ("*", x, ("+", y, z)), ("+", ("*", x, y), ("*", z, x)))
    yield "expanded", (copies, live, _rows(4, -2, 4, -3)), ("-", split, ("*", y, z))

    # Neither row has a zero multiplier. Adding both makes y disappear.
    bias = ("col", 0, 1)
    centered = ((-5, 6, 0, 0), (1, -1, 0, 0))
    yield "centered", (centered, _rows(2, 3, 3, -1, 5)), (
        "+", ("*", ("+", x, 2), y), bias
    )

    # The first source is still needed through two other fields.
    pairs = ((5, 2, 6, 9), (-7, -5, 4, 0))
    zero = ("*", ("-", x, x), ("+", y, 1))
    yield "correlated", (pairs, copies), ("+", zero, ("*", bias, ("col", 0, 2)))

    # Cancel the x*z coefficient, then reintroduce that same monomial.
    gone = ("-", ("*", x, z), ("*", z, x))
    more = ("+", ("*", -3, y), ("*", y, 3))
    again = ("*", ("-", ("*", 3, x), ("*", 2, x)), z)
    yield "revived", (_rows(2, -3), _rows(6, 6, 5, 4), _rows(7, 4, 4)), (
        "+", ("+", gone, more), again
    )

    # Four factors of four terms. Each odd-numbered source cancels.
    tables = ()
    expr = 1
    for i in range(4):
        active = tuple((0,) * i + (v,) + (0,) * (3 - i)
                       for v in (limit, limit, -limit, 0))
        unused = ((0, 0, 0, -limit), (0, 0, 0, limit - 1))
        tables += (active, unused)
        a, b = ("col", 2 * i, i), ("col", 2 * i + 1, 3)
        factor = ("-", ("+", a, b), ("+", b, i + 1))
        expr = ("*", expr, factor)
    yield "interleaved", tables, expr
