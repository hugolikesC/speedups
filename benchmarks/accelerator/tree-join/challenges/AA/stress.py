"""Small exhaustive cases for siblings joined through one root column."""


def cases():
    low, high = -(1 << 31), (1 << 31) - 1

    # Each pair of children agrees on a key, but no key is common to all.
    tables = (
        ((1, low, 7, 8), (1, 0, 7, 8), (1, high, 7, 8)),
        ((1, low, 7, 8), (1, 0, 7, 8)),
        ((1, 7, 0, 8), (1, 7, high, 8)),
        ((1, 7, 8, high), (1, 7, 8, low)),
    )
    yield "pairwise_only", tables, ((0, 1, 1), (0, 1, 2), (0, 1, 3)), 1

    # The group label itself controls all three independent multiplicities.
    tables = (
        ((2, 0, -7, 0),) * 2 + ((-3, 0, 9, 0),),
        ((3, -7, 0, 0),) * 2 + ((2, 9, 0, 0),),
        ((-2, 0, -7, 0), (1, 0, -7, 0), (-2, 0, -7, 0), (-2, 0, 9, 0)),
        ((1, 0, 0, -7),) * 4 + ((1, 0, 0, 9),) * 2,
    )
    yield "unequal_copies", tables, ((0, 2, 1), (0, 2, 2), (0, 2, 3)), 2

    # One child sum cancels at key zero. Another is zero from a single row.
    tables = (
        ((5, -10, 8, 0), (-1, 7, 8, 1), (2, 8, 8, 2)),
        ((1, 0, 8, 8), (-1, 0, 8, 8), (0, 1, 8, 8), (3, 2, 8, 8)),
        ((4, 8, 0, 8), (4, 8, 0, 8), (2, 8, 1, 8), (-3, 8, 2, 8)),
    )
    yield "zero_still_matches", tables, ((0, 3, 1), (0, 3, 2)), 1

    # A label spans keys and one key spans labels. Group only after joining.
    tables = (
        ((2, 3, 5, 0), (-1, 6, 5, 0), (1, 6, -4, 0)),
        ((2, 0, 0, 3), (-1, 0, 0, 3), (4, 0, 0, 6)),
        ((3, 3, 0, 0), (5, 6, 0, 0), (-1, 6, 0, 0)),
        ((-1, 0, 3, 0), (2, 0, 6, 0)),
    )
    yield "crossed_labels", tables, ((0, 1, 3), (0, 1, 1), (0, 1, 2)), 2

    # Four roles share the same tuple object. Two even use the same column.
    lookup = ((2, 0, 0, 1), (-1, 0, 1, 0), (3, 1, 0, 0))
    root = ((1, 9, 0, -8), (2, 9, 1, 7))
    edges = ((0, 2, 1), (0, 2, 2), (0, 2, 3), (0, 2, 1))
    yield "four_roles", (root,) + (lookup,) * 4, edges, 3

    # Both direct children have keys 4, 6 and 7. Only 4 survives both subtrees.
    tables = (
        ((1, 10, 0, 4), (3, 5, 0, 6), (2, -1, 0, 7)),
        ((2, 4, 11, 0), (5, 4, 12, 0), (1, 6, 13, 0), (2, 7, 14, 0)),
        ((-2, 21, 4, 0), (1, 22, 6, 0), (2, 23, 7, 0)),
        ((3, 0, 0, 11), (-1, 0, 0, 11), (1, 0, 0, 13)),
        ((4, 0, 21, 0), (2, 0, 23, 0)),
        ((3, 0, 4, 0), (-1, 0, 4, 0), (1, 0, 6, 0), (1, 0, 7, 0)),
    )
    edges = ((0, 3, 1), (0, 3, 2), (1, 2, 3), (2, 1, 2), (1, 1, 2))
    yield "filtered_branches", tables, edges, 1

    # Equal labels and shared keys can hide a difference on a third edge.
    tables = (
        ((2, -5, 3, 4), (-3, -5, 3, 9), (1, 6, 3, 9), (0, 7, 3, 4), (-4, 6, 4, 4)),
        ((2, 3, 0, 0), (-1, 3, 0, 0), (3, 4, 0, 0)),
        ((-2, 0, 0, 3), (2, 0, 0, 4)),
        ((5, 0, 4, 0), (1, 0, 4, 0)),
    )
    yield "extra_root_key", tables, ((0, 2, 1), (0, 2, 3), (0, 3, 2)), 1

    # An odd signed total beyond the exact integer range of binary64.
    root = ((high, high, 0, low), (high - 1, high, 0, low))
    edges = tuple((0, 3, 1 + i % 3) for i in range(11))
    leaves = tuple(
        ((weight,) + tuple(low if c == col else c for c in (1, 2, 3)),) * copies
        for (_, _, col), weight, copies in zip(
            edges, (1,) * 8 + (3, -11, 31), (3,) * 8 + (1, 1, 1)
        )
    )
    yield "eleven_siblings", (root,) + leaves, edges, 1
