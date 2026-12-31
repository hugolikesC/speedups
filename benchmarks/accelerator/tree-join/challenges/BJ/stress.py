"""Counterexamples to replacing a join with a test for existence."""


def cases():
    low, high = -(2**31), 2**31 - 1

    # One more copy changes both aggregates without changing key membership.
    root = ((3, 7, -4, 0),)
    leaf = ((1, 0, 7, 0),) * 2
    yield "duplicate_leaf", (root, leaf), ((0, 1, 2),), 2

    # Both keys have combined child weight one, with different multiplicities.
    roots = root + ((3, 8, 1, 0),)
    leaves = ((1, 0, 7, 0), (2, 9, 8, 1), (-1, 5, 8, 2), (0, 3, 8, 3))
    yield "unit_sum", (roots, leaves), ((0, 1, 2),), 2

    # A vanishing weighted sum still represents two choices.
    roots = ((2**26, 0, low, high),)
    leaves = ((2**28, high, 0, 0), (-(2**28), high, 0, 0))
    yield "cancelled", (roots, leaves), ((0, 3, 1),), 2

    # Two independent sets of witnesses for one root key.
    roots = ((-2, -5, 0, 8),)
    left = ((1, 1, -5, 10), (1, 2, -5, 20))
    right = ((1, 3, 0, -5), (1, 4, 0, -5), (1, 5, 0, -5))
    yield "siblings", (roots, left, right), ((0, 1, 2), (0, 1, 3)), 3

    # A unique direct match can have multiple completions further down.
    roots = ((-3, -5, 2, 10),)
    middle = ((4, 91, 7, 2),)
    leaves = ((2, 91, 0, 1), (2, 91, 0, 2), (-1, 91, 0, 3), (8, 92, 0, 4))
    yield "unique_parent", (roots, middle, leaves), ((0, 2, 3), (1, 1, 1)), 1

    # Middle rows have two, three or zero descendants. A whole label disappears.
    roots = ((2, 99, 12, -8), (-4, 99, 15, -99))
    middle = ((1, 12, 3, 0), (-2, 12, 4, 0), (10, 12, 5, 0), (-3, 15, 5, 1))
    leaves = ((1, 0, 0, 3), (1, 1, 0, 3), (1, 0, 0, 4), (1, 1, 0, 4), (1, 2, 0, 4))
    yield "uneven_fanout", (roots, middle, leaves), ((0, 2, 1), (1, 2, 3)), 3

    # Repeated roots and a zero-weight root contribute their full counts.
    roots = (
        (2, 10, high, 0), (0, 11, low, 0), (2, 10, high, 0),
        (1, 12, 0, 0), (-1, 10, low, 0),
    )
    leaves = ((1, 10, 0, 0),) * 2 + ((1, 11, 0, 0),) * 3
    yield "root_groups", (roots, leaves), ((0, 1, 1),), 2

    # All tables have a single key, even at the deepest leaves.
    unit = ((1, 0, 0, 0),)
    tables = (unit,) + (unit * 3,) * 5 + (unit * 2,) * 6
    edges = tuple(((c - 1) // 2, 1 + c % 3, 1 + (c + 1) % 3) for c in range(1, 12))
    yield "nested_choices", tables, edges, 1
