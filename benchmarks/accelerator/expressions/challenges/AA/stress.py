"""Matches with zero scores, signed cancellation and reused expressions."""


def cases():
    # Literal zero preserves every match but never invents a missing label.
    root = ((4, 0, -3, 12),) * 2 + ((5, 0, 2, 12), (6, 0, 99, 0))
    child = ((0, 4, 0, 1),) * 2 + ((0, 5, 0, 1),)
    yield "literal_zero", (root, child), ((0, 0, "==", 1),), 2, 0

    # The inclusive prefix reaches zero at two distinct nonempty cuts.
    root = tuple((label, 0, 0, key) for label, key in (
        (40, 3), (-1, 1), (99, 0), (5, 2), (20, 4), (6, 2)
    ))
    child = tuple((k, w, 0, 0) for k, w in ((3, -5), (2, 0), (1, 3), (4, 5), (2, -3)))
    yield "tied_prefix", (root, child), ((0, 3, ">=", 0),), 0, ("col", 1, 1)

    # A zero sum of differences can still have a positive sum of squares.
    root = ((0, 0, 0, 8), (0, 0, 1, -4), (0, 0, 2, 13), (-1, 0, 0, 5))
    child = ((1, -3, 0, 0), (1, 3, 0, 0), (2, 0, 0, 0))
    delta = ("-", ("col", 0, 0), ("col", 1, 1))
    yield "suffix_square", (root, child), ((0, 2, "<", 0),), 3, ("*", delta, delta)

    # The full child sum is zero. Removing a bucket can expose either sign.
    root = ((2, 1, 1, 0), (1, 2, 2, 0), (3, 3, 3, 0), (4, 4, 4, 0),
            (2, 9, 1, 0), (2, 9, 2, 0))
    child = ((1, 0, 0, 5), (2, 0, 0, -5), (3, 0, 0, 0))
    part = ("*", ("col", 0, 0), ("col", 1, 3))
    yield "double_exclusion", (root, child), ((0, 2, "!=", 0),), 1, ("+", part, part)

    # Cancelling a branch from the formula leaves its three physical choices.
    root = ((7, 1, 2, 0), (-1, 2, 3, 0), (0, 3, -1, 0))
    free = ((-2, 0, 0, 0), (2, 0, 0, 0), (0, 0, 0, 0))
    child = ((0, 0, 2, 0), (4, 0, 2, 0), (5, 0, 3, 0))
    shared = ("*", ("col", 1, 0), ("+", ("col", 0, 0), ("col", 2, 0)))
    score = ("+", ("-", shared, shared), ("*", ("col", 0, 2), ("col", 2, 0)))
    edges = ((0, 0, "*", 1), (0, 1, "<=", 2))
    yield "unused_after_fold", (root, free, child), edges, 0, score

    # Cancellation can happen within a branch or across unequal branch sizes.
    root = ((2, 1, 0, -3), (0, 1, 0, 8), (5, 2, 0, 4), (5, 3, 0, 6), (2, 4, 0, 2))
    middle = ((2, 3, 1, 0), (4, -1, 1, 0), (3, 5, 2, 0), (0, 3, 3, 0), (2, -3, 4, 0))
    leaf = ((2, 1, 0, 0), (-2, 2, 0, 0), (6, 3, 0, 0), (10, 4, 0, 0))
    edges = ((0, 1, "==", 2), (1, 0, ">", 1))
    score = ("*", ("col", 0, 0), ("*", ("col", 1, 1), ("col", 2, 0)))
    yield "nested_signs", (root, middle, leaf), edges, 3, score

    # Keep a small residual between two equal large products, at 95 nodes.
    v = 1_000_000
    root = ((v, 1, 0, 101), (-v, 1, 0, -101), (v, 2, 0, 8))
    child = ((v, 1, 7, 6), (-v, 1, 4, 5), (v, 2, 2, 5))
    giant = ("col", 0, 0)
    for i in range(22):
        giant = ("*", giant, ("col", i % 2, 0))
    residual = ("-", ("col", 1, 2), ("col", 1, 3))
    score = ("-", ("+", giant, residual), giant)
    yield "small_residual", (root, child), ((0, 1, "==", 1),), 3, score

    # Six uses of the same difference give 64 terms before collection.
    root = ((1, v - 2, 0, 1),) * 2 + ((2, -v, 0, -2), (3, 0, 0, 3))
    child = ((1, 0, v - 4, 0), (1, 0, v, 0), (2, 0, -v, 0), (4, 0, 5, 0))
    zeros = ((0, 0, 0, 0),) * 4
    tables = (root, child) + (zeros,) * 4
    edges = ((0, 0, "==", 0), (0, 1, "*", 2), (1, 0, "*", 2),
             (2, 0, "*", 0), (3, 3, "*", 1))
    delta = ("-", ("col", 0, 1), ("col", 1, 2))
    cube = ("*", ("*", delta, delta), delta)
    yield "sixth_power", tables, edges, 3, ("*", cube, cube)
