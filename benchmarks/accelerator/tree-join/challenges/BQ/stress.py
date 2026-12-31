"""Sibling matches that depend on correlations within a parent row."""


def cases():
    lo, hi = -(2**31), 2**31 - 1
    fork = ((0, 1, 1), (0, 2, 1))

    # The two parents have identical column distributions in both cases.
    left = ((2, 1, 0, 0),)
    right = ((-5, 20, 0, 0),)
    root = ((3, 1, 10, 7), (3, 2, 20, 7))
    yield "split_pair", (root, left, right), fork, 3
    root = ((3, 1, 20, 7), (3, 2, 10, 7))
    yield "swapped_pair", (root, left, right), fork, 3

    # Every pair of siblings has a witness. No row satisfies all three.
    root = ((1, 0, 0, 1), (1, 0, 1, 0), (1, 1, 0, 0))
    probe = ((1, 0, 0, 0),)
    edges = ((0, 1, 1), (0, 2, 2), (0, 3, 3))
    yield "pairwise_only", (root, probe, probe, probe), edges, 1

    # Group 4 has no witness. Groups -5 and 8 have different reasons for zero.
    root = (
        (2, 1, 1, -5), (2, 1, 1, -5),
        (2, 1, 2, 4), (2, 2, 1, 4), (0, 3, 1, 8),
    )
    left = ((3, 1, 0, 0), (-3, 1, 0, 0), (7, 3, 0, 0))
    right = ((4, 1, 0, 0),) * 2
    yield "zero_weight_groups", (root, left, right), fork, 3

    # Two rows offer key 42 to the root. Each fails a different child.
    root = ((5, -2, 0, 42), (-3, 2, 0, 43), (-3, 2, 0, 43))
    middle = ((2, 42, 11, 80), (3, 42, 12, 81), (-2, 43, 11, 81))
    left = ((4, 9, 11, 0),)
    right = ((-5, 0, 0, 81),)
    edges = ((0, 3, 1), (1, 2, 2), (1, 3, 3))
    yield "buried_split", (root, middle, left, right), edges, 1

    # Only descendants expose the disjoint coverage in group 6.
    root = ((2, 1, 10, 6), (-7, 2, 20, 6), (3, 3, 30, -1))
    left = ((3, 1, 11, 0), (4, 2, 12, 0), (5, 3, 13, 0))
    right = ((2, 10, 0, 21), (3, 20, 0, 22), (-1, 30, 0, 23))
    right_filter = ((2, 22, 0, 0), (-3, 23, 0, 0))
    left_filter = ((3, 0, 11, 0), (2, 0, 13, 0))
    tables = (root, left, right, right_filter, left_filter)
    yield "split_after_filtering", tables, fork + ((2, 3, 1), (1, 2, 2)), 3

    # Equal marginal frequencies pair high fanout with low or high fanout.
    root = (
        ((lo, 1, 10, hi), (lo, 2, 20, hi)) * 4
        + ((lo, 1, 20, lo), (lo, 2, 10, lo)) * 4
        + ((lo, 1, 30, 0), (lo, 3, 20, 0))
    )
    left = ((2, 1, 0, 0),) * 30 + ((-3, 2, 0, 0),) * 2
    right = ((-5, 10, 0, 0),) * 2 + ((7, 20, 0, 0),) * 30
    yield "skewed_multiplicity", (root, left, right), fork, 3

    # Two siblings share the first field. They agree only at zero.
    root = ((5, lo, 1, -9), (5, 0, 2, -9), (5, hi, 1, -9), (-2, 0, 1, 7))
    a = ((1, 11, 22, lo), (3, 11, 22, 0))
    b = ((4, 33, 0, 44), (-1, 33, hi, 44))
    c = ((-5, 1, 0, 0),)
    edges = ((0, 1, 3), (0, 1, 2), (0, 2, 1))
    yield "shared_key_limits", (root, a, b, c), edges, 3
