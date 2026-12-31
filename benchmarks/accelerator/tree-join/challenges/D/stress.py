"""Sibling joins that lose information when summarized before matching."""


def _leaf(*pairs):
    return tuple((w, key, 0, 0) for w, key in pairs)


def cases():
    fork = ((0, 2, 1), (0, 3, 1))
    paired = ((1, 42, 10, 100), (1, 42, 20, 200))
    crossed = ((1, 42, 10, 200), (1, 42, 20, 100))
    left = _leaf((2, 10), (2, 10), (3, 20))
    right = _leaf((5, 100), (5, 100), (5, 100), (7, 200))

    # Both one-column projections are identical, including multiplicities.
    yield "paired_keys", (paired, left, right), fork, 1
    yield "crossed_keys", (crossed, left, right), fork, 1

    # Each child matches a different parent row, with no common choice.
    yield "split_support", (paired, _leaf((2, 10)), _leaf((7, 200))), fork, 1

    # Correlated, anticorrelated and cancelling pairs in three root groups.
    low, high = -(2**31), 2**31 - 1
    root = (
        (1, low, high, 7), (1, 0, 0, 7),
        (1, low, 0, -7), (1, 0, high, -7),
        (1, 0, high, 0), (1, 0, 0, 0),
    )
    a = ((1, 0, 0, low), (-1, 0, 0, 0))
    b = ((1, 0, high, 0), (-1, 0, 0, 0))
    yield "signed_groups", (root, a, b), ((0, 1, 3), (0, 2, 2)), 3

    # Both children must use exactly the same key on each row.
    root = ((2, 7, 3, 9), (-2, 8, 3, 9), (1, 9, 3, 9))
    a = _leaf((3, 7), (4, 8), (9, 9))
    b = _leaf((5, 7), (11, 8), (-1, 10))
    yield "shared_column", (root, a, b), ((0, 1, 1), (0, 1, 1)), 3

    # The correlation can occur at an internal node with a shared incoming key.
    root = ((2, 5, 4, 9), (-3, 6, 4, 9), (4, 5, 4, -1))
    bridge = ((1, 5, 10, 100), (2, 5, 20, 200),
              (1, 6, 10, 200), (1, 6, 20, 100))
    a = _leaf((2, 10), (3, 20))
    b = _leaf((5, 100), (7, 200))
    edges = ((0, 1, 1), (1, 2, 1), (1, 3, 1))
    yield "internal_bridge", (root, bridge, a, b), edges, 3

    # Summing parent weights over any one dimension erases every sign.
    cube = tuple(((-1) ** (x + y + z), x, y, z)
                 for x in (0, 1) for y in (0, 1) for z in (0, 1))
    signs = _leaf((1, 0), (-1, 1))
    edges = ((0, 1, 1), (0, 2, 1), (0, 3, 1))
    yield "signed_cube", (cube, signs, signs, signs), edges, 2

    # After descendant filtering only the third root row remains, twice.
    root = paired + ((1, 42, 30, 300),)
    a = ((1, 10, 1, 0), (1, 20, 2, 0), (1, 30, 3, 0))
    b = ((1, 100, 4, 0), (1, 200, 5, 0), (1, 300, 6, 0))
    a_child = _leaf((5, 1), (7, 3), (-7, 3))
    b_child = _leaf((11, 5), (13, 6))
    edges = fork + ((1, 2, 1), (2, 2, 1))
    yield "filtered_branches", (root, a, b, a_child, b_child), edges, 1
