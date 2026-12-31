"""Small exact group statistics with no edge or a single directed edge."""


def cases():
    low, high = -(1 << 31), (1 << 31) - 1

    yield "empty_root", ((),), (), 1
    yield "zero_only", (((0, high, 7, low),),), (), 3

    solo = (
        (high, 7, high, 4),
        (low, 7, 0, 4),
        (high, 7, high, 4),
        (low, 7, 0, -8),
        (5, 99, low, 0),
        (-5, 99, low, -2),
        (0, 1, -1, 2),
        (0, 1, -1, 2),
    )
    yield "solo_bag", (solo,), (), 2

    # Reversing the edge preserves the pairs but changes the label source.
    many = (
        (2, 901, -4, 11),
        (2, 901, -4, 11),
        (-1, 902, 9, 11),
        (5, 903, -4, 22),
        (0, 904, 7, 22),
        (4, 905, 8, 33),
        (-3, 906, 9, 22),
    )
    few = (
        (3, 11, 40, 905),
        (-1, 11, -7, 901),
        (2, 22, 40, 904),
        (-2, 44, 7, 906),
    )
    yield "many_first", (many, few), ((0, 3, 1),), 2
    yield "few_first", (few, many), ((0, 1, 3),), 2

    # The label is the join key. The total is odd beyond binary64 precision.
    parent = ((low, 8, high, 10), (low + 1, 9, high, 11))
    child = ((1 << 22, 10, 5, high), ((1 << 22) - 1, 11, 6, high))
    yield "at_bound", (parent, child), ((0, 2, 3),), 2

    # Swapping the key indices would create two spurious matches.
    parent = ((1, -1, 4, low), (-4, 1, 6, high))
    child = ((2, 4, 0, low), (-2, 6, 2, high))
    yield "false_cross", (parent, child), ((0, 1, 2),), 3

    # Both roles may select the same physical row.
    shared = (
        (2, 7, 0, 0),
        (3, -3, 0, 1),
        (-3, -3, 1, 0),
        (0, 5, 1, 1),
        (1, 7, 9, 11),
    )
    yield "self_join", (shared, shared), ((0, 3, 2),), 1
