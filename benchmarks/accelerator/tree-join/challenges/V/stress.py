"""Only the selected root column supplies group labels."""


def cases():
    low, high = -(2**31), 2**31 - 1

    # Even a complete child subtree needs a root row.
    yield (
        "empty_root",
        ((), ((2, 0, 4, 9), (3, low, 5, 8)), ((4, 0, 6, 7), (5, low, 7, 6))),
        ((0, 2, 1), (1, 1, 1)),
        2,
    )

    # Zero lies inside the root's label range but is absent from its domain.
    yield (
        "gap_in_root",
        (
            ((2, -8, 16, 100), (-3, 8, 17, 200)),
            ((5, 10, -8, 0), (7, 11, 0, 1), (-4, 12, 8, 2)),
        ),
        ((0, 1, 2),),
        1,
    )

    # The siblings agree on -1 and 0. Neither key exists in the root.
    yield (
        "siblings_without_root",
        (
            ((3, 11, 5, low), (4, 12, 6, high)),
            ((1, low, 1, 7), (2, -1, 2, 8), (2, 0, 2, 9)),
            ((1, 8, high, 0), (3, 5, -1, 1), (-2, 6, 0, 2)),
        ),
        ((0, 3, 1), (0, 3, 2)),
        3,
    )

    # Child column two is unrelated to root column two. Even the row that
    # happens to contain -7 in that column has no matching parent.
    yield (
        "unrelated_column",
        (
            ((5, 77, -7, 101), (2, 77, 12, 102), (-1, 88, -7, 103)),
            ((4, 1, 600, 77), (-4, 2, 601, 77), (3, 3, 602, 88), (9, 4, -7, 99)),
        ),
        ((0, 1, 3),),
        2,
    )

    # Two intermediate keys absent from every root column are indispensable.
    yield (
        "hidden_chain_keys",
        (
            ((2, 5, 10, 1), (-1, 9, 10, 3)),
            ((3, -300, 8, 5), (-2, -301, 7, 9), (9, -302, 5, 777)),
            ((1, 12, -300, 0), (1, 12, -300, 0), (4, 13, -301, 0), (-1, 0, -302, 1)),
        ),
        ((0, 1, 3), (1, 1, 2)),
        1,
    )

    # The two branches use disjoint local keys in the group column.
    yield (
        "separate_branch_keys",
        (
            ((2, 1, 10, 20), (-3, 2, 11, 22)),
            ((3, 20, 5, 101), (1, 22, 6, 102), (2, 99, 3, 109)),
            ((4, 12, 20, 201), (5, 1, 22, 202), (-1, 6, 99, 209)),
            ((2, 0, 101, 0), (-1, 0, 102, 0), (3, 0, 109, 0)),
            ((1, 201, 0, 0), (0, 202, 0, 0), (1, 209, 0, 0)),
        ),
        ((0, 3, 1), (0, 3, 2), (1, 3, 2), (2, 3, 1)),
        3,
    )

    # One extra root row admits all 15 cubed combinations for key -5.
    root = ((4, 44, 4, 6), (-2, 55, 8, 7))
    children = (
        ((2, 0, 300, 4), (1, 0, 301, 8)) + ((-2, 0, 400, -5),) * 15,
        ((3, 4, 0, 0), (-2, 8, 0, 0)) + ((3, -5, 0, 0),) * 15,
        ((5, 300, 0, 0), (1, 301, 0, 0)) + ((-1, 400, 0, 0),) * 15,
    )
    edges = ((0, 2, 3), (0, 2, 1), (1, 2, 1))
    yield "missing_fanout_key", (root, *children), edges, 2
    yield "admitted_fanout_key", (root + ((-1, 6, -5, 7),), *children), edges, 2
