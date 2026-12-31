"""Root rows that share a label but disagree on whether a full join exists."""


def cases():
    low, high = -(1 << 31), (1 << 31) - 1

    # The root weights would cancel if summed before testing the join.
    yield "miss_first", (
        ((-5, 4, 9, 0), (5, 4, 6, 0)),
        ((3, 6, 0, 0),),
    ), ((0, 2, 1),), 1

    # Reverse the rows and move the keys and grouping label.
    yield "miss_last", (
        ((5, 6, 0, 4), (-5, 9, 0, 4)),
        ((3, 0, 6, 0),),
    ), ((0, 1, 2),), 3

    # Both labels reach each branch. Only label 2 reaches both in one row.
    yield "split_witnesses", (
        ((11, -2, 5, 0), (13, -2, 0, 6),
         (7, 2, 5, 0), (17, 2, 5, 6), (3, 2, 0, 6)),
        ((-3, 5, 0, 0),),
        ((2, 0, 0, 6),),
    ), ((0, 2, 1), (0, 3, 3)), 1

    # Ten swaps preserve the starting key but only key 2 reaches the leaf.
    root = ((9, 1, -8, 0), (-3, 2, -8, 0), (5, 1, 4, 0))
    swap = ((1, 1, 2, 0), (-1, 2, 1, 0))
    leaf = ((5, 2, 0, 0),)
    edges = ((0, 1, 1),) + tuple((p, 2, 1) for p in range(1, 11))
    yield "last_link", (root,) + (swap,) * 10 + (leaf,), edges, 2

    # One child checks the label itself, the other checks a row-specific key.
    yield "zero_survivor", (
        ((2, 12, 4, 0), (0, 11, 4, 0), (7, 11, 4, 3), (-4, 11, 4, -6)),
        ((3, 0, 11, 0), (3, 0, 11, 0)),
        ((2, 0, 0, 0), (-1, -6, 0, 0)),
    ), ((0, 1, 2), (0, 3, 1)), 3

    # Duplicate roots and duplicate child rows cancel a different live key.
    yield "duplicate_cancellation", (
        ((3, high, 5, 0), (2, low, 5, 0), (4, low, 99, 0),
         (-8, high, 99, 0), (2, low, 5, 0), (-1, low, 8, 0)),
        ((1, 5, 0, 0), (1, 5, 0, 0), (2, 5, 0, 0),
         (8, 8, 0, 0), (8, 8, 0, 0)),
    ), ((0, 2, 1),), 1

    # The two child key sets overlap only at 0 and 1.
    yield "shared_column", (
        ((3, low, 5, 0), (-2, 0, 5, 0), (11, high, 5, 0),
         (2, 1, -3, 0), (7, high, -3, 0)),
        ((5, 0, 0, low), (-2, 0, 0, 0), (2, 0, 0, 0), (4, 0, 0, 1)),
        ((3, 0, 0, 0), (1, 0, 0, 0), (-5, high, 0, 0), (-3, 1, 0, 0)),
    ), ((0, 1, 3), (0, 1, 1)), 2

    # Every label's first and last rows miss. Interior hits can be far apart.
    root = tuple((low if i % 2 else high, i, i % 4 - 2, 7) for i in range(32))
    child = ((65536, 16, 0, 0), (-65536, 9, 0, 0), (1, 9, 0, 0),
             (0, 14, 0, 0), (2, 25, 0, 0))
    yield "interleaved_labels", (root, child), ((0, 1, 1),), 2
