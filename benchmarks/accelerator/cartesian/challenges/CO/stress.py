"""Sign changes in affine factors tied to specific source rows."""


def _column(values, k=0):
    return tuple((0,) * k + (v,) + (0,) * (3 - k) for v in values)


def cases():
    x, y = ("col", 0, 0), ("col", 1, 0)
    tables = (_column((-2, 1, 5)), _column((1, 2)))
    falling = ("-", 3, ("*", 2, x))
    rising = ("-", ("*", x, 2), 3)
    yield "offset_first", tables, ("*", falling, ("-", y, 4))
    yield "offset_last", tables, ("*", ("+", -4, y), rising)

    # Both factors use the very same x. The second table only repeats choices.
    yield "negative_square", tables, ("*", rising, falling)

    paired = ((-2, 0, -1, 0), (1, 0, 2, 0), (5, 0, 4, 0))
    other_field = ("*", -1, ("+", ("col", 0, 2), 1))
    yield "paired_fields", (paired, _column((0, 1, 4))), (
        "*", ("*", falling, other_field), ("-", 1, y)
    )

    z = ("col", 2, 3)
    offsets = (_column((-1, 3)), _column((1, 1, 4)), _column((1, 5, 7, 8), 3))
    a = ("-", 5, ("*", x, 2))
    b = ("+", ("*", -3, y), 4)
    c = ("-", z, 7)
    yield "nested_subtraction", offsets, ("-", a, ("-", b, c))

    # Two cross terms cancel pointwise, leaving the bias on a third table.
    first = ("*", ("-", ("-", 3, x), x), ("-", y, 4))
    second = ("*", ("+", y, -4), rising)
    bias = ("+", 1, ("*", -2, z))
    yield "surviving_bias", tables + (_column((4, 0), 3),), (
        "+", first, ("+", second, bias)
    )

    scale = 1_000_000
    ax = ("*", scale, x)
    factor = ("-", ax, 1)
    swapped = ("+", -1, ("*", x, scale))
    negated = ("-", 0, ("-", 1, ax))
    yield "shifted_cube", (_column((-scale, scale)),), (
        "*", factor, ("*", swapped, negated)
    )

    sources = tuple(
        _column((-2, 0, 1, 4) if i < 4 else (0, 3), i % 4)
        for i in range(8)
    )
    expr = None
    for i in range(8):
        field = ("col", i, i % 4)
        if i % 3 == 0:
            part = ("-", ("*", field, 3), 2)
        elif i % 3 == 1:
            part = ("+", 2, ("*", -3, field))
        else:
            part = ("-", 2, ("*", 3, field))
        expr = part if expr is None else ("*", expr, part)
    yield "eight_sources", sources, expr
