"""Four pairs of joins at tied endpoints. Each pair changes only strictness."""


def cases():
    # The maximum occurs three times, twice as an identical physical row.
    high = 1_000_000
    tables = (
        ((3, 7, high, -2), (-2, -5, high - 1, 4),
         (3, 7, high, -2), (1, 0, high - 2, 6)),
        ((0, 4, 11, high), (1, 6, 7, high - 1), (0, 4, 11, high),
         (4, -3, 5, high), (2, -2, 9, high - 2)),
    )
    expr = ("*", ("col", 0, 0), ("col", 1, 1))
    for name, op in (("ceilinglt", "<"), ("ceilingle", "<=")):
        yield name, tables, ((0, 2, op, 3),), 1, expr

    # The minimum has two, one and zero extensions for its three rows.
    low = -1_000_000
    tables = (
        ((4, 5, 2, low + 1), (-9, 1, 3, low), (4, -1, 4, low + 2)),
        ((low, 10, 2, 4), (low + 1, 30, 3, -1), (low, 20, -4, 3),
         (low + 2, 40, 4, 2), (low, 50, 8, -9)),
        ((5, 1, 10, 8), (7, 2, 30, 6), (-2, 3, 10, 4),
         (-4, 4, 20, 2), (-2, 5, 40, 0), (7, 2, 30, 6)),
    )
    expr = ("+", ("*", ("col", 0, 1), ("col", 1, 2)),
                 ("*", ("col", 1, 3), ("col", 2, 0)))
    for name, op in (("floorgt", ">"), ("floorge", ">=")):
        yield name, tables, ((0, 3, op, 0), (1, 1, "==", 2)), 0, expr

    # The first two parents sit exactly at both siblings' outermost keys.
    tables = (
        ((-7, 8, 2, 1), (-7, 8, -1, -2), (-4, 6, 2, 3), (-8, 9, 0, 0)),
        ((1, -7, 1, 2), (2, -4, 3, -1), (3, -7, -4, -2), (4, -2, 2, 6)),
        ((2, 0, 8, 1), (1, 2, 4, 3), (-3, 4, 8, 5), (4, 6, 6, 7)),
    )
    x, y, z = ("col", 0, 3), ("col", 1, 2), ("col", 2, 0)
    expr = ("*", ("-", ("*", y, y), x), ("+", z, x))
    for name, a, b in (("openband", "<", ">"), ("closedband", "<=", ">=")):
        yield name, tables, ((0, 0, a, 1), (0, 1, b, 2)), 2, expr

    # The only smaller key has no descendant. Every viable comparison is a tie.
    tables = (
        ((2, -5, 1, 11),),
        ((0, 0, 4, 2), (1, 0, -1, -3), (0, 0, 4, 2), (2, 0, 4, 100)),
        ((40, 5, 0, 7), (41, -2, 0, 3), (42, 99, -1, 2)),
        ((4, 0, 1, 40), (-1, 0, 2, 40), (2, 0, 3, 41)),
        ((7, 0, 3, 1), (2, 1, -1, 0)),
    )
    pair = ("*", ("col", 1, 3), ("col", 2, 1))
    subtotal = ("*", ("-", pair, ("col", 3, 0)), ("col", 4, 2))
    expr = ("+", subtotal, -1)
    for name, op in (("flatgt", ">"), ("flatge", ">=")):
        edges = ((0, 0, "!=", 0), (1, 1, op, 2), (2, 0, "==", 3), (2, 1, "*", 2))
        yield name, tables, edges, 3, expr
