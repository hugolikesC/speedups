"""Tree joins whose sibling and descendant tables are separated in the input."""


def cases():
    # The last table is a second child of the root, after a complete subtree.
    yield "after_grandchild", (
        ((1, 4, 6, 30), (2, 4, 5, 10)),
        ((-2, 4, 8, 0),),
        ((3, 0, 0, 8),),
        ((5, 0, 6, 0),),
    ), ((0, 1, 1), (1, 2, 3), (0, 2, 2)), 3

    # Two valid numberings of one tree. The two branches interpret the same
    # raw key values differently. The third branch uses the grouping column.
    root = ((1, 1, 1, -3), (2, 2, 2, 12), (1, 1, 2, 0))
    left = ((2, 1, 10, 0), (-3, 2, 20, 0))
    right = ((5, 20, 0, 1), (7, 10, 0, 2))
    left_end = ((1, 0, 10, 0), (2, 0, 20, 0))
    right_end = ((-1, 0, 0, 20), (3, 0, 0, 10))
    scale = ((1, -3, 0, 0), (2, 0, 0, 0), (1, 12, 0, 0))
    yield "braid", (root, left, right, left_end, scale, right_end), (
        (0, 1, 1), (0, 2, 3), (1, 2, 2), (0, 3, 1), (2, 1, 3),
    ), 3
    yield "renumbered_braid", (root, right, right_end, left, left_end, scale), (
        (0, 2, 3), (1, 1, 3), (0, 1, 1), (3, 2, 2), (0, 3, 1),
    ), 3

    # Both branches use 5 at their tips. Only the final pair cancels.
    yield "cancelled_tail", (
        ((2, 44, 7, 9),),
        ((-1, 7, 5, 0),),
        ((3, 5, 0, 9),) * 2,
        ((3, 5, 0, 0),) * 2,
        ((2, 5, 0, 0), (-2, 5, 0, 0)),
    ), ((0, 2, 1), (0, 3, 3), (1, 2, 1), (2, 1, 1)), 1

    # Root children 1 and 4 agree only on key 8. Table 5 still affects child 1.
    yield "late_shared_key", (
        ((1, 7, 2, 6), (2, 8, 2, 7), (3, 9, 2, 8)),
        ((1, 100, 3, 7), (-1, 100, 3, 8)),
        ((2, 2, 4, 0),),
        ((2, 0, 4, 0),),
        ((3, 0, 8, 0), (7, 0, 9, 0)),
        ((1, 0, 0, 100), (2, 0, 0, 100)),
    ), ((0, 1, 3), (0, 2, 1), (2, 2, 2), (0, 1, 2), (1, 1, 3)), 3

    # Children 3 and 5 each match a different row of table 1.
    yield "split_witness", (
        ((1, 3, 4, 0),),
        ((1, 3, 8, 9), (1, 3, 9, 8)),
        ((1, 4, 7, 0),),
        ((1, 8, 0, 0),),
        ((1, 7, 0, 0),),
        ((1, 8, 0, 0),),
    ), ((0, 1, 1), (0, 2, 1), (1, 2, 1), (2, 2, 1), (1, 3, 1)), 3

    # Revisit parents at several depths. The link from 6 to 8 removes one
    # root group while the last child doubles the surviving multiplicity.
    yield "return_to_middle", (
        ((-1, 9, -1, 8), (2, 7, 0, 8)),
        ((1, 9, 4, 5), (2, 7, 4, 6)),
        ((3, 8, 4, 9),),
        ((1, 4, 2, 1),),
        ((1, 2, 0, 0), (-2, 2, 1, 0)),
        ((2, 4, 0, 0),),
        ((1, 5, 0, 10), (1, 6, 0, 11)),
        ((-1, 1, 0, 0),),
        ((1, 11, 0, 0),),
        ((1, 9, 0, 0),) * 2,
    ), (
        (0, 1, 1), (0, 3, 1), (1, 2, 1), (3, 2, 1), (2, 2, 1),
        (1, 3, 1), (3, 3, 1), (6, 3, 1), (2, 3, 1),
    ), 2

    # Two choices at each table. Both extreme labels have 2**11 matches.
    parents = (0, 0, 1, 0, 2, 1, 5, 3, 4, 2, 6)
    root = ((-1024, 0, 0, 2**31 - 1), (1024, 0, 0, -(2**31)))
    branches = tuple(((8, p, child, 0),) * 2 for child, p in enumerate(parents, 1))
    yield "twelve_tables", (root,) + branches, tuple((p, 2, 1) for p in parents), 3
