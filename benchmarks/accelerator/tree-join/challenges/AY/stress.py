"""Adversarial signed endpoints for weighted joins and ordered group labels."""

LO = -(1 << 31)
HI = (1 << 31) - 1


def cases():
    # Full signed span with unsorted labels and a cancelling upper endpoint.
    root = ((3, LO, 0, HI), (2, HI, 0, 0), (-2, 1, 0, LO),
            (5, 0, 0, -1), (7, 0, 0, LO + 1), (9, 0, 0, HI - 1),
            (-3, 0, 1, HI))
    yield "signed_labels", (root,), (), 3

    # Dropping the sign bit would merge two different pairs of keys.
    root = ((1, HI, LO, 0), (2, 0, HI, -1), (-1, LO, 0, HI), (3, -1, HI, LO))
    child = ((7, 0, HI, LO), (11, 0, LO, HI), (13, HI, 0, -1), (-5, LO, 1, 0))
    yield "sign_bit", (root, child), ((0, 1, 3),), 1

    # Neither endpoint occurs in the selected child column.
    root = ((3, LO, HI, LO), (4, HI, LO, HI))
    child = ((1, LO, LO + 1, HI), (1, HI, HI - 1, LO),
             (2, LO, -1, LO), (-3, HI, 0, HI))
    yield "neighbors_only", (root, child), ((0, 1, 2),), 3

    # An adjacent key passes the first join and fails the second.
    root = ((2, LO, HI, 0), (-3, HI, LO, 0), (5, LO + 1, LO, LO))
    middle = ((7, HI, 0, LO), (-2, LO, 0, HI), (11, LO + 1, 0, LO + 1))
    tail = ((3, 0, LO, HI), (4, 1, HI, LO))
    yield "crossed_paths", (root, middle, tail), ((0, 1, 3), (1, 1, 2)), 2

    # Siblings share an endpoint. Cancellation and a literal zero both survive.
    root = ((2, 0, LO, HI), (2, 0, LO, HI), (-3, 0, HI, LO))
    first = ((5, LO, 0, HI), (-5, LO, 0, HI), (0, HI, 0, LO))
    second = ((7, HI, 0, LO), (7, HI, 0, LO), (-6, LO, 0, HI), (1, LO, 0, HI))
    yield "zero_survives", (root, first, second), ((0, 2, 1), (0, 2, 3)), 3

    # Both child keys vary inside each group and must stay paired by row.
    root = ((1, LO, HI, LO), (2, HI, LO, LO), (-4, LO, LO, HI), (3, HI, HI, HI))
    first = ((2, HI, LO, 0), (5, LO, HI, 0))
    second = ((7, LO, HI, 0), (-3, HI, LO, 0))
    yield "paired_columns", (root, first, second), ((0, 1, 2), (0, 2, 1)), 3

    # LO + 1 and HI have equal magnitude. The weights also span signed i32.
    root = ((LO, LO, LO, HI), (HI, LO + 1, HI, LO), (3, HI, HI, HI), (-2, 0, LO, LO))
    child = ((3, 0, LO, 0), (-2, 0, LO + 1, 0), (5, 0, HI, 0), (7, 0, 0, 0))
    yield "equal_magnitudes", (root, child), ((0, 1, 2),), 2

    # Each next table flips the required endpoint.
    root = ((3, LO, HI, LO), (-2, HI, LO, HI))
    links = ((2, LO, HI, LO), (-1, HI, LO, HI))
    edges = tuple((c - 1, 2, 1) for c in range(1, 12))
    yield "alternating_chain", (root,) + (links,) * 11, edges, 3
