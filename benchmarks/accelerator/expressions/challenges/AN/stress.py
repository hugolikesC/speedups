"""A table can affect the join even when the formula ignores its fields."""


def cases():
    yield "emptyroot", ((), ((1, 2, 3, 4),)), ((0, 0, "*", 1),), 0, ("col", 1, 2)

    # The independent factor changes from zero rows to three identical rows.
    roots = ((2, 7, 4, 1), (-1, 7, 4, 2), (3, -2, 9, 1), (5, 12, 8, 0))
    priced = ((2, -1, 0, 4), (-2, 1, 0, 4), (3, 0, 0, 9))
    edges = ((0, 2, "==", 3), (0, 3, "*", 1))
    expr = ("*", ("col", 0, 0), ("col", 1, 0))
    yield "emptyfactor", (roots, priced, ()), edges, 1, expr
    yield "copies", (roots, priced, ((99, -6, 7, 3),) * 3), edges, 1, expr

    # The middle table supplies both the threshold and the leaf lookup.
    roots = ((2, 5, 20, 0), (4, 0, 30, 0), (7, -1, 40, 0))
    middle = ((0, 2, 0, 7), (0, 2, 0, 7), (0, 4, 0, 8), (0, 6, 0, 99))
    leaf = ((7, 3, 0, 0), (7, -1, 0, 0), (8, 4, 0, 0))
    edges = ((0, 0, "<=", 1), (1, 3, "==", 0))
    expr = ("-", ("col", 2, 1), ("col", 0, 1))
    yield "emptybridge", (roots, (), leaf), edges, 2, expr
    yield "bridge", (roots, middle, leaf), edges, 2, expr

    # Eliminating a cancelled field must preserve its table's eligibility rule.
    roots = ((1, 7, -1, 4), (2, 7, 3, 5), (3, 9, 4, 6), (4, 11, 0, 0))
    other = ((1, 9, 0, -8), (1, 9, 0, -8), (2, 0, 1, 9))
    x = ("col", 1, 3)
    expr = ("+", ("col", 0, 2), ("-", x, x))
    yield "cancelled", (roots, other), ((0, 0, "!=", 0),), 1, expr

    # Each branch has support in the same group, on different root rows.
    roots = ((1, 2, 0, 7), (2, 1, 0, 7))
    tables = (roots, ((1, 0, 0, 0),), ((0, 0, 2, 0),))
    yield "disjoint", tables, ((0, 0, ">", 0), (0, 1, ">=", 2)), 3, ("-", 17, -5)

    # An independent child has a constrained descendant. Seven pairs survive.
    roots = tuple((k, 0, 0, 0) for k in (-1000000, 1000000, -1000000, 0))
    left = tuple((0, 0, x, 0) for x in (1, 2, 2, 3))
    right = tuple((0, x, 0, 0) for x in (1, 2, 3, 3))
    pad = tuple(((0, 0, 0, 0),) * n for n in (4, 2, 2, 2, 2))
    edges = (
        (0, 1, "*", 2), (1, 2, "<", 1), (0, 0, "*", 0), (3, 2, "*", 3),
        (2, 3, "*", 2), (0, 2, "*", 1), (5, 0, "*", 1),
    )
    yield "constant", (roots, left, right, *pad), edges, 0, -1000000
