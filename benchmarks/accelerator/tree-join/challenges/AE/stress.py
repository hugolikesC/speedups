"""Eight twelve-table examples with a decisive missing or restored match."""


def _links(length, outgoing=2, incoming=1):
    return tuple((i, outgoing, incoming) for i in range(length))


def cases():
    low, high = -(1 << 31), (1 << 31) - 1

    # The missing key occurs only in unused columns of the final table.
    prefix = tuple(tuple((w, i, i + 1 if i < 10 else low, -91) for w in (14, 13))
                   for i in range(11))
    yield "last_key_absent", prefix + (((-3, 0, low, low),),), _links(11), 3
    yield "last_key_restored", prefix + (((-3, low, low, low),),), _links(11), 3

    # The root can reach only positive keys. The leaf accepts only a negative one.
    lanes = (((1, -41, 0, 1),),) + tuple(
        ((2, 0, i, i + 1), (1, 0, -i, -i - 1)) for i in range(1, 11)
    )
    end = ((-1, 11, -11, 11),)
    yield "orphan_suffix", lanes + (end,), _links(11, 3, 2), 1
    bridge = lanes[-1] + ((0, 0, 10, -11),) * 2
    yield "zero_weight_bridge", lanes[:-1] + (bridge, end), _links(11, 3, 2), 1

    # Each leaf has a parent row, but no single row supports both leaves.
    spine = tuple(((1, i, i + 1, -7),) * 2 for i in range(9))
    fork = ((1, 9, 3, 8), (1, 9, 4, 7))
    branches = (fork, ((1, 0, 0, 3),), ((1, 0, 7, 0),))
    edges = _links(9) + ((9, 2, 3), (9, 3, 2))
    yield "sibling_row_conflict", spine + branches, edges, 2

    # Both leaves need the same column. Only the largest key survives.
    fork = ((2, 9, low, 0), (-3, 9, high, 0), (5, 9, 0, 0))
    left = ((1, 0, 0, low), (2, 0, 0, high), (-1, 0, 0, high))
    right = ((1, 0, high, 0), (1, 0, high, 0), (3, 0, 0, 0))
    edges = _links(9) + ((9, 2, 3), (9, 2, 2))
    yield "shared_key_survivor", spine + (fork, left, right), edges, 3

    # A final sibling tests the root before rows with like labels may be merged.
    root = ((7, high, 1, 20), (5, low, 1, 10), (9, 0, 1, 30),
            (-3, low, 1, 40), (2, high, 1, 50))
    path = tuple(((1, i, i + 1, 0),) * 2 for i in range(1, 11))
    gate = ((-1, 30, 50, 20), (1, 30, 50, 10), (2, 30, 50, 40))
    yield "late_root_gate", (root,) + path + (gate,), _links(10) + ((0, 3, 3),), 1

    # From the leaves upward all combinations survive until the very last join.
    root = ((1, -1, 0, 7),)
    tail = tuple(((1, i, -1, i - 1),) * copies
                 for i, copies in enumerate((2,) * 9 + (1, 32), 1))
    yield "missing_root_link", (root,) + tail, _links(11, 1, 3), 2
