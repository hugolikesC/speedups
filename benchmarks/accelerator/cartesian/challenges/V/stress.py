"""Small exact sums where reducing a singleton can change a product."""


def cases():
    # No variable remains after substitution, but the result is nonzero.
    single = ((0, -3, 5, 1),)
    yield (
        "single",
        (single,),
        ("*", ("-", ("col", 0, 1), ("col", 0, 2)), ("+", ("col", 0, 3), 2)),
    )

    # Identical syntax and row counts, with one changed scalar. The last
    # table never appears in the expression, even when the product survives.
    left = ((0, 3, 1, 2), (4, -1, 2, 5))
    right = ((5, 1, 1, 1), (5, 1, 1, 1), (-2, 3, 4, 1))
    unused = ((9, 9, 9, 9),) * 2
    term = ("-", ("*", ("col", 0, 1), ("col", 2, 0)), 19)
    expr = ("+", ("*", ("col", 1, 2), term), 7)
    for name, scalar in (("muted", 0), ("activated", -2)):
        gate = ((1, 8, scalar, -4),)
        yield name, (left, gate, right, unused), expr

    # All choices give a nonzero left operand. The two different columns
    # on the right become equal only after reading the last table.
    four = ((1, 2, -1, 0), (2, 2, 3, -4), (6, -1, 7, 0), (3, 8, -8, -1))
    tables = (four,) * 5 + (four[:2],) * 2 + (((4, 13, 13, -1),),)
    product = ("+", ("col", 0, 0), ("col", 0, 1))
    for i in range(1, 7):
        product = ("*", product, ("+", ("col", i, 0), ("col", i, 1)))
    yield "hiddenzero", tables, ("*", product, ("-", ("col", 7, 1), ("col", 7, 2)))

    # Both fields sum to zero, while their products within rows do not.
    balanced = ((-3, 2, 0, 1), (3, -2, 0, 1), (0, 0, 1, 1))
    negative = ((-2, 7, 8, 9),)
    yield (
        "balanced",
        (balanced, negative),
        ("*", ("*", ("col", 0, 0), ("col", 1, 0)), ("col", 0, 1)),
    )

    # A zero subterm leaves a square and two distinct copies of the same row.
    xy = ((0, 5, 0, 0), (-2, 0, 0, 0), (-2, 0, 0, 0), (1, 2, 0, 0))
    x = ("col", 1, 0)
    surviving = ("+", ("*", ("col", 0, 1), ("col", 1, 1)), x)
    yield "partial", (((3, 0, 7, 4),), xy), ("*", surviving, ("*", x, ("col", 0, 0)))

    # Simplifying away the only reference to the empty source cannot create rows.
    yield "empty", (negative, (), unused), ("-", ("col", 0, 0), ("*", 0, ("col", 1, 3)))

    # The largest legal binary tree by node count, with one monomial.
    power = ("col", 0, 3)
    for _ in range(6):
        power = ("*", power, power)
    yield "wide", (((1, 2, 3, -1000000),), unused), power
