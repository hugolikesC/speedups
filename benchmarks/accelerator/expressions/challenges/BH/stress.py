"""Eight checks of complement aggregation for unequal join keys."""


def cases():
    # Every child is forbidden. Neither output label should appear.
    parents = ((5, 8, 0, 1), (5, -3, 0, 1))
    child = ((0, 0, 5, -8), (0, 0, 5, 4))
    yield "allties", (parents, child), ((0, 0, "!=", 2),), 1, -9

    # The grand total is zero, but both nonempty equality buckets have mass.
    parents = ((0, 0, 9, 0), (0, 0, -1, 0), (0, 0, 2, 0))
    child = ((6, -1, 0, 0), (-12, 2, 0, 0), (6, -1, 0, 0))
    yield "balanced", (parents, child), ((0, 2, "!=", 1),), 2, ("col", 1, 0)

    # A zero-sum excluded bucket still removes two choices per parent.
    parents = ((2, 7, 0, 1), (-1, 7, 0, 2), (2, 7, 0, 1), (-3, -1, 0, 1))
    child = ((1, 3, 0, 0), (1, -3, 0, 0), (2, 5, 0, 0), (3, -1, 0, 0))
    expr = ("*", ("col", 0, 0), ("col", 1, 1))
    yield "mixed", (parents, child), ((0, 3, "!=", 0),), 1, expr

    # Child rows admit three, one and zero grandchild choices.
    parents = ((0, 0, 5, 0), (0, 1, 6, 0), (0, 2, 7, 0))
    child = ((0, 1, 3, 0), (1, 2, -2, 0), (2, 3, 10, 0))
    leaf = ((0, 0, 1, 1), (0, 0, 4, 1), (0, 0, -3, 2))
    edges = ((0, 1, "!=", 0), (1, 1, "<=", 3))
    yield "descendants", (parents, child, leaf), edges, 2, ("*", ("col", 1, 2), ("col", 2, 2))

    # Contributions forbidden by both sibling edges overlap.
    parents = ((0, 1, 0, 0), (0, 2, 0, 0), (0, 3, 0, 0))
    left = ((3, 0, 1, 0), (3, 0, 1, 0), (-2, 0, 2, 0))
    right = ((7, 0, 0, 1), (4, 0, 0, 2), (-5, 0, 0, 2), (2, 0, 0, 3))
    edges = ((0, 1, "!=", 2), (0, 1, "!=", 3))
    combined = ("+", ("col", 1, 0), ("col", 2, 0))
    yield "siblings", (parents, left, right), edges, 1, ("*", combined, combined)

    # Unequal adjacent binary keys force equal endpoints.
    parents = ((0, 0, 0, 0), (0, 0, 0, 1))
    child = ((2, 0, 0, 0), (3, 1, 0, 0))
    leaf = ((0, 0, 0, -4), (0, 0, 1, 5))
    edges = ((0, 3, "!=", 1), (1, 1, "!=", 2))
    expr = ("+", ("-", ("col", 0, 3), ("col", 2, 2)), ("*", ("col", 1, 0), ("col", 2, 3)))
    yield "alternating", (parents, child, leaf), edges, 3, expr

    # A detached comparison supplies three choices for every root row.
    parents = ((-2, 5, 0, 9), (4, 2, 0, 9), (-2, -1, 0, 9))
    child = ((4, 2, 0, 0), (5, -1, 0, 0))
    leaf = ((7, 4, 0, 0), (7, 4, 0, 0), (2, 5, 0, 0))
    edges = ((0, 3, "*", 0), (1, 0, "!=", 1))
    expr = ("+", ("col", 0, 1), ("*", ("col", 1, 1), ("col", 2, 0)))
    yield "detached", (parents, child, leaf), edges, 0, expr

    # Subtract a large bucket from a total just one unit larger.
    m = 1_000_000
    parents = ((m, 0, 0, 0), (-m, 0, 0, 0))
    child = ((m, 0, 0, -m),) * 1024 + ((-m, 0, 0, -m),) * 1023 + ((1, 0, 0, m),)
    square = ("*", ("col", 1, 0), ("col", 1, 0))
    yield "residue", (parents, child), ((0, 0, "!=", 3),), 0, ("*", square, square)
