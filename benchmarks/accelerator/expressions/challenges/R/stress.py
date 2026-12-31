"""Small trees with sibling predicates on a shared parent field."""


def cases():
    root = ((11, 1, -1, 7), (-5, 0, 2, 9), (3, -1, 3, 7))
    tie = (0, 2, 9, 4)
    pool = (tie, (-1, -4, 3, 0), (1, 5, 5, 2), tie)
    tables = (root, pool, pool)
    score = ("*", ("col", 1, 1), ("col", 2, 1))
    yield "strict", tables, ((0, 1, ">", 0), (0, 1, "<", 0)), 0, score
    yield "inclusive", tables, ((0, 1, ">=", 0), (0, 1, "<=", 0)), 0, score

    # Label 4 satisfies each branch somewhere, never on the same row.
    root = ((1, 7, 4, -2), (2, 8, -7, 0), (3, 9, 4, 2))
    left = ((6, -1, 5, 4), (0, 0, -1, 2))
    right = ((8, 2, 0, 7), (6, -1, 1, 8))
    edges = ((0, 3, ">=", 1), (0, 3, "<=", 2))
    yield "crossed", (root, left, right), edges, 2, -13

    # Equality, its complement and opposite inclusive bounds share the key.
    root = ((0, 4, 4, 8), (1, 5, 6, 3), (-1, -2, 3, 1))
    side = ((2, 3, -1, 7), (-2, 4, 0, 7), (5, 5, 1, 8), (2, 6, 0, 0))
    edges = ((0, 0, "==", 2), (0, 0, "!=", 2), (0, 0, ">=", 0), (0, 0, "<=", 0))
    a, b = ("col", 1, 0), ("col", 2, 0)
    score = ("*", ("-", a, b), ("+", a, b))
    yield "complement", (root, side, side, root, root), edges, 0, score

    # The incoming key of an internal table also bounds its two children.
    root = tuple((9, 5, k, 0) for k in (1, 2, -1, 0))
    mid = ((0, -1, 3, 8), (1, 4, -1, 9), (0, 3, 8, 7), (-1, 2, 1, 6))
    left = tuple((k, 9, 1, 8) for k in (1, -1, 0))
    right = tuple((4, 7, 7, k) for k in (0, 2, 1))
    edges = ((0, 2, "<=", 0), (1, 0, ">=", 0), (1, 0, "<", 3))
    score = ("*", ("col", 1, 1), ("-", ("col", 3, 3), ("col", 2, 0)))
    yield "interior", (root, mid, left, right), edges, 2, score

    # The same child table has different surviving rows in the two roles.
    root = tuple((0, t, t, 7) for t in (2, 0, 3, 1))
    side = ((102, 9, 8, 2), (100, 4, 7, 0), (101, 9, 2, 1))
    left = ((100, 2, 7, 0), (102, 5, 5, 0), (100, -2, 9, 0))
    right = ((-1, 0, 101, 8), (3, 0, 102, 7), (1, 0, 102, 0))
    edges = ((0, 2, ">=", 3), (0, 2, "<=", 3), (1, 0, "==", 0), (2, 0, "==", 2))
    score = ("+", ("col", 0, 2), ("*", ("col", 3, 1), ("col", 4, 0)))
    yield "branches", (root, side, side, left, right), edges, 1, score

    # Three constant cutoffs leave a noncontiguous subset of the root.
    m = 1_000_000
    root = ((m, -1, 3, -9), (1, m, 0, -3), (-m, 1, 0, 4),
            (1, 0, 0, 3), (m, -1, 3, -9), (1, -m, 0, 8))
    tables = (root, ((2, -1, 9, 0),) * 2, ((3, 1, 1, 1),), ((0, 2, 4, 8),) * 3)
    edges = ((0, 1, ">=", 1), (0, 1, "<=", 3), (0, 1, "!=", 0))
    x = ("col", 0, 0)
    square = ("*", x, x)
    yield "masked", tables, edges, 3, ("*", ("col", 0, 1), ("*", square, square))

    # All seven operators on one field. Only the two zero roots survive.
    all_keys = tuple((k, 3, 7, 8) for k in (0, 1, -1, 0))
    low = ((-1, 4, 8, 2), (0, 7, 8, 8))
    high = ((0, -1, 3, 2), (1, 4, 5, 5))
    free = tuple((k, 8, 1, 2) for k in (-2, 0, 3, 4))
    tables = (all_keys, all_keys, all_keys, low, low, high, high, free)
    edges = tuple((0, 0, op, 0) for op in ("==", "!=", ">", ">=", "<", "<=", "*"))
    score = ("col", 7, 0)
    for child in range(1, 7):
        score = ("*", score, ("+", 2, ("col", child, 0)))
    yield "seven", tables, edges, 0, score
