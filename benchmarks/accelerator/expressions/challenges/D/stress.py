"""Direction and equality at child-key boundaries."""


def cases():
    # The parent threshold is zero. Two physical child rows equal it.
    root = ((5, 17, 0, -6),)
    child = ((1, 9, 7, 10), (2, 0, 3, 4), (1, -2, 7, 8),
             (2, 0, 3, 4), (8, 3, 2, -3))
    for name, op in (("above", "<"), ("aboveinclusive", "<=")):
        yield name, (root, child), ((0, 2, op, 1),), 0, ("col", 1, 3)

    # Here the key columns, grouping field and comparison direction change.
    root = ((2, 9, 5, -4), (-3, -5, -2, 7))
    child = ((7, 1, 4, 2), (-1, 2, 3, -3), (5, 4, 6, 1),
             (4, 8, 4, -6), (-1, 2, 3, -3))
    weighted = ("*", ("col", 0, 2), ("col", 1, 0))
    for name, op in (("below", ">"), ("belowinclusive", ">=")):
        yield name, (root, child), ((0, 0, op, 3),), 1, weighted

    # A pair of duplicate parents can match only a zero gap.
    high = (2, 5, 8, 1_000_000)
    root = (high, (1, 5, -9, -1_000_000), high)
    child = ((1_000_000, 0, 0, 0), (-1_000_000, 0, 0, 0), (0, 0, 0, 0))
    gap = ("-", ("col", 1, 0), ("col", 0, 3))
    yield "extremes", (root, child), ((0, 3, "<=", 0),), 2, ("*", gap, gap)

    # Both siblings compare against the very same pivot.
    root = ((8, 0, 1, -4), (6, 0, 3, -4))
    left = ((8, 3, 0, 0), (8, 0, 0, 0), (8, 1, 0, 0))
    right = ((4, 0, 1, 0), (1, 0, 1, 0), (3, 0, 1, 0))
    edges = ((0, 2, ">", 1), (0, 2, "<=", 0))
    yield "between", (root, left, right), edges, 3, ("-", ("col", 2, 0), ("col", 1, 1))

    # A middle row uses separate incoming and outgoing comparison columns.
    root = ((2, 9, 7, 0), (0, -6, 7, 0))
    middle = ((0, 2, 4, 9), (2, -1, -3, 8), (4, 0, 5, 7))
    leaf = ((1, 1, 1, -1), (1, 1, 1, 3), (1, 1, 1, 2), (1, 1, 1, 0))
    edges = ((0, 0, ">=", 0), (1, 1, "<", 3))
    value = ("*", ("col", 1, 2), ("-", ("col", 2, 3), ("col", 1, 1)))
    yield "valley", (root, middle, leaf), edges, 1, value

    # No child of a matching middle row passes the final strict test.
    root = ((7, 1, 4, 0), (8, 2, 5, 0))
    middle = ((7, 2, 0, 0), (8, 3, 0, 0))
    leaf = ((3, 4, 0, 0), (4, 5, 0, 0))
    yield "pruned", (root, middle, leaf), ((0, 0, "==", 0), (1, 1, ">", 0)), 2, -13
