"""Eight small trees with repeated root projections."""


def cases():
    low, high = -(1 << 31), (1 << 31) - 1

    # Identical support and length, with one root copy moved between keys.
    a = (1, low, 4, 0)
    b = (1, high, 4, 0)
    leaf = ((3, 0, 0, low), (2, 0, 0, low), (-1, 0, 0, high))
    link = ((0, 1, 3),)
    yield "extra_high", ((a, b, b), leaf), link, 2
    yield "extra_low", ((a, b, a), leaf), link, 2
    # The unused column distinguishes every row but leaves the projection intact.
    hidden = ((1, high, 4, 103), (1, low, 4, 101), (1, high, 4, 102))
    yield "hidden_copies", (hidden, leaf), link, 2

    # A cancelling pair preserves the root weight sum in the larger group.
    root = (
        (low, low, 7, 0),
        (low, high, 7, 1),
        (high, high, 7, 2),
        (-high, high, 7, 3),
    )
    leaf = ((-3, 0, 7, 0), (1, 0, 7, 0))
    yield "equal_sums", (root, leaf), ((0, 2, 2),), 1

    # A zero weight, cancellation plus zero, and a genuinely unmatched key.
    root = (
        (0, 11, 1, low),
        (5, 11, 2, 0),
        (-5, 11, 3, 0),
        (0, 11, 4, 0),
        (1, 12, 5, high),
    )
    leaf = ((1, 11, 0, 0), (1, 11, 0, 0), (-1, 11, 0, 0))
    yield "zero_or_absent", (root, leaf), ((0, 1, 1),), 3

    # Both children use the grouping column. Only one accepts label zero.
    root = (
        (1, 1, low, 7), (1, 2, low, 8), (1, 3, low, 9),
        (1, 1, high, 7), (1, 1, high, 7), (4, 1, 0, 1),
    )
    left = ((2, 0, 0, low), (-1, 0, 0, low), (5, 0, 0, high), (1, 0, 0, 0))
    right = ((3, low, 0, 0), (3, low, 0, 0), (2, high, 0, 0), (-1, high, 0, 0))
    yield "shared_label", (root, left, right), ((0, 2, 3), (0, 2, 1)), 2

    # Each join column contains three ones and three twos. Moving both extra
    # copies changes only the joint frequency of the two keys.
    cells = ((1, 1, 1, 9), (1, 1, 2, 9), (1, 2, 1, 9), (1, 2, 2, 9))
    left = ((1, 0, 1, 7), (1, 0, 2, 8))
    right = ((3, 1, 0, 0),) + ((-1, 2, 0, 0),) * 3
    grandchild = ((4, 0, 7, 0), (-1, 0, 8, 0), (-1, 0, 8, 0))
    edges = ((0, 1, 2), (0, 2, 1), (1, 3, 2))
    for label, extra in (("diagonal", (cells[0], cells[3])),
                         ("off_diagonal", (cells[1], cells[2]))):
        yield label, (cells + extra, left, right, grandchild), edges, 3
