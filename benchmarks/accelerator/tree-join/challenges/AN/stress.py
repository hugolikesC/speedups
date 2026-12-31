"""Eight small trees whose unrelated key columns share numeric values."""


def cases():
    # Every same-position key agrees. The required cross-column pair differs.
    root = ((2, 7, -1, 99),)
    leaf = ((-3, 7, -1, 99),)
    yield "position_decoy", (root, leaf), ((0, 1, 2),), 3

    # The two true matches are copies. Only the decoy agrees by position.
    root = ((2, 9, 5, 4),)
    leaf = ((-3, 5, 4, 9), (5, 9, 5, 4), (-3, 5, 4, 9))
    yield "cross_column", (root, leaf), ((0, 1, 3),), 2

    # The group label and lookup key overlap, sometimes within one row.
    low, high = -(1 << 31), (1 << 31) - 1
    root = (
        (2, low, high, low),
        (-1, high, low, high),
        (2, low, low, high),
        (0, 0, high, low),
    )
    leaf = ((4, low, high, high), (-2, high, low, low), (-2, high, low, high))
    yield "label_collision", (root, leaf), ((0, 2, 1),), 1

    # Equal child column numbers do not imply a shared parent column.
    root = ((1, 3, 4, 0), (2, 4, 3, 1), (1, 3, 3, 2))
    left = ((2, 11, 3, 4), (3, 11, 4, 3))
    right = ((-5, 12, 3, 4), (7, 12, 4, 3), (7, 12, 4, 3))
    yield "split_siblings", (root, left, right), ((0, 1, 2), (0, 2, 2)), 3

    # The reverse layout shares a parent column and uses different child columns.
    root = ((1, 8, 6, 1), (-2, 8, 7, 2))
    left = ((1, 6, 1, 7), (-1, 6, 1, 7), (4, 7, 1, 6))
    right = ((6, 7, 1, 6), (-3, 6, 1, 7))
    yield "shared_parent", (root, left, right), ((0, 2, 1), (0, 2, 3)), 3

    # Only the pairing of incoming and outgoing middle keys changes.
    root = ((1, 5, 9, -2), (-2, 9, 5, -1))
    end = ((4, 5, 9, 5), (-3, 9, 5, 9), (1, 9, 5, 9))
    edges = ((0, 1, 1), (1, 2, 1))
    crossed = ((3, 5, 9, 5), (-1, 9, 5, 9))
    straight = ((3, 5, 5, 5), (-1, 9, 9, 9))
    yield "crossed_relay", (root, crossed, end), edges, 3
    yield "straight_relay", (root, straight, end), edges, 3

    # Identical grandchild tables represent independent choices of rows.
    root = ((1, 1, 2, 0), (-1, 2, 1, 1), (2, 1, 1, 2))
    left = ((2, 1, 7, 0), (-1, 2, 8, 0))
    right = ((3, 2, 7, 0), (5, 1, 8, 0))
    leaf = ((2, 7, 3, 11), (-1, 7, 4, 22), (3, 8, 4, 11))
    edges = ((0, 1, 1), (0, 2, 1), (1, 2, 1), (2, 2, 1))
    yield "twin_descendants", (root, left, right, leaf, leaf), edges, 3
