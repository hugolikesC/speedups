"""Tiny tree joins that distinguish absent rows, absent keys and zero sums."""


def cases():
    """Yield eight independent inputs with exact integer keys and weights."""
    yield "empty_root", ((),), (), 3
    yield "zero_root", (((0, 0, 0, 0),),), (), 3

    # Both children could match a fabricated all-zero root.
    yield "empty_root_with_children", (
        (),
        ((2, 0, 7, 7),),
        ((-3, 1, 0, 2), (4, 1, 0, 2)),
    ), ((0, 1, 1), (0, 2, 2)), 3

    # The two inputs differ only in the child's join key.
    root = ((2, 0, 9, -4),)
    edge = ((0, 1, 2),)
    yield "present_zero", (root, ((-3, 11, 0, 12),)), edge, 3
    yield "absent_zero", (root, ((-3, 11, 1, 12),)), edge, 3

    # Zero lies in the child key range but is absent from the join column.
    yield "zero_gap", (
        ((3, -1, 0, 0), (7, 0, 0, -8), (-2, 1, 0, 9)),
        ((4, 0, -1, 0), (4, 0, -1, 0), (-5, 0, 1, 0)),
    ), edge, 3

    # Both children admit zero. Only the first admits two.
    yield "cancel_siblings", (
        ((5, 8, 0, -1), (5, 8, 0, -1), (-2, 9, 1, 0), (7, 12, 2, 0)),
        ((3, 0, 0, 9), (-3, 0, 0, 9), (4, 1, 0, 9), (1, 2, 0, 9)),
        ((2, 42, 9, 0), (0, 43, 5, 0), (-2, 42, 9, 1)),
    ), ((0, 2, 1), (0, 2, 3)), 2

    # The root's zero key matches locally but lacks a compatible grandchild.
    low, high = -(2**31), 2**31 - 1
    yield "pruned_zero_link", (
        ((2, 0, 14, 11), (-2, low, 17, 0), (3, high, 13, -2)),
        ((4, 0, 31, 9), (-3, low, 32, 0), (0, high, 34, 0)),
        ((-5, -1, 0, 0),),
    ), ((0, 1, 1), (1, 3, 2)), 3
