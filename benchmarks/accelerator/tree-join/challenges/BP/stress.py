"""Counterexamples to returning groups in the order rows were encountered."""


def cases():
    root = ((4, 1, 0, 0), (-3, 0, 0, 0))
    yield "first_pair", (root,), (), 1

    labels = (2147483647, 100, 20, 10, 2, 0, -1, -2, -10, -2147483648)
    root = tuple((1, 0, 0, value) for value in labels)
    yield "signed_decimal", (root,), (), 3

    # Even when all totals vanish, every distinct label survives.
    root = (
        (3, 0, 7, 1), (1, 0, -4, 1), (-3, 0, 7, 1), (0, 0, 10, 1),
        (1, 0, -4, 1), (-2, 0, -4, 1), (0, 0, 0, 1),
    )
    yield "zero_buckets", (root,), (), 2

    # The group key is also the join key. Neither scan gives numeric order.
    root = ((2, 9, 0, 0), (-2, -1, 0, 0), (1, 3, 0, 0), (4, 2, 0, 0))
    child = (
        (-3, 0, 0, 3), (1, 0, 0, 9), (5, 0, 0, 2),
        (-2, 0, 0, -1), (-1, 0, 0, 2),
    )
    yield "child_order", (root, child), ((0, 1, 3),), 1

    # Early rows for labels 0 and -8 fail. Label 77 never matches.
    root = (
        (1, 99, 0, 0), (3, 98, 0, -8), (-1, 44, 0, 77), (2, 4, 0, 12),
        (-3, 5, 0, -8), (1, 6, 0, 0), (1, 4, 0, 12), (-3, 5, 0, -8),
    )
    child = ((2, 0, 5, 0), (-2, 0, 4, 0), (3, 0, 6, 0), (1, 0, 4, 0))
    yield "late_matches", (root, child), ((0, 1, 2),), 3
    yield "reversed_matches", (root[::-1], child[::-1]), ((0, 1, 2),), 3

    # One label fails at a grandchild and another fails on the other branch.
    root = (
        (1, 0, 8, 0), (-1, 1, 22, 1), (2, 2, -9, 2),
        (3, 3, 0, 3), (1, 4, -17, 4), (-2, 1, -3, 5),
    )
    left = (
        (1, 99, 0, 0), (1, 10, 0, 1), (2, 10, 0, 2),
        (1, 11, 0, 3), (1, 10, 0, 4),
    )
    right = ((1, 3, 0, 0), (2, 2, 0, 0), (1, 1, 0, 0), (1, 0, 0, 0))
    leaf = ((-1, 0, 11, 0), (1, 0, 10, 0), (1, 0, 10, 0))
    edges = ((0, 1, 3), (0, 1, 1), (1, 1, 2))
    yield "surviving_branches", (root, left, right, leaf), edges, 2

    # A stride coprime to 32 visits each label once in a scrambled order.
    root = tuple((1, 0, (13 * i + 11) % 32 - 16, i) for i in range(32))
    child = tuple((1, i, 0, 0) for i in range(31, -1, -1))
    yield "dense_stride", (root, child), ((0, 3, 1),), 2
