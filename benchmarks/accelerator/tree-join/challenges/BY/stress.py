"""Signed copies in leaf tables of exact weighted tree joins."""


def cases():
    yield (
        "balanced_twins",
        (((7, 16, -5, 88),), ((3, 0, 21, 16), (-3, 0, 21, 16))),
        ((0, 1, 3),),
        2,
    )

    yield (
        "uneven_copies",
        (
            ((2, 44, 7, 17), (-3, 12, 8, -5)),
            (
                (5, 7, -1, 5),
                (-5, 8, -1, 5),
                (-5, 7, -1, 5),
                (5, 8, -1, 5),
                (5, 7, -1, 5),
                (-5, 8, -1, 5),
                (-5, 7, -1, 5),
                (-5, 8, -1, 5),
                (5, 7, -1, 5),
            ),
        ),
        ((0, 2, 1),),
        3,
    )

    # The same rows serve two independent roles, with different key columns.
    leaf = (
        (2, 4, 1, 6), (-2, 4, 1, 6), (2, 4, 1, 6),
        (-3, 1, 4, 7), (3, 1, 4, 7), (-3, 1, 4, 7), (-3, 1, 4, 7),
    )
    yield (
        "independent_siblings",
        (((3, 4, -3, 11),) * 2, leaf, leaf),
        ((0, 1, 1), (0, 1, 2)),
        2,
    )

    lo, hi = -(1 << 31), (1 << 31) - 1
    yield (
        "zero_or_missing",
        (
            (
                (3, hi, 44, hi), (2, 0, 44, 0), (6, -8, 44, 19),
                (1, lo, 44, lo), (4, 1, 44, 17),
            ),
            (
                (5, 9, lo, 6), (-5, 9, lo, 6), (8, 9, 0, 6),
                (-8, 9, 0, 6), (-2, 9, hi, 6), (0, 9, -8, 6),
            ),
            (
                (1, 9, 6, lo), (-1, 9, 6, lo), (3, 9, 6, hi),
                (4, 9, 6, 1), (-4, 9, 6, 1), (2, 9, 6, -8),
            ),
        ),
        ((0, 1, 2), (0, 1, 3)),
        3,
    )

    yield (
        "mixed_subtree",
        (
            ((2, -6, 0, 9), (-3, 8, 0, 11)),
            ((4, 10, 9, 0), (-5, 20, 9, 0), (7, 30, 9, 0), (3, 10, 11, 0)),
            (
                (6, 44, 1, 10), (-6, 44, 1, 10),
                (-7, 44, 1, 20), (7, 44, 1, 20), (-7, 44, 1, 20),
            ),
        ),
        ((0, 3, 2), (1, 1, 3)),
        1,
    )

    # The outer products exceed binary64's consecutive integer range.
    factor = (1 << 27) + 1
    weight = (1 << 26) + 1
    yield (
        "low_bit_after_cancellation",
        (
            ((factor, 73, 0, -7),),
            ((weight, 73, 1, 1), (1, 73, 1, 1), (-weight, 73, 1, 1)),
        ),
        ((0, 1, 1),),
        3,
    )

    yield (
        "opposite_group_residues",
        (
            ((4, 1, 9, 6), (2, 2, 9, 6), (-1, 2, 9, -9)),
            (
                (3, 1, 0, 2), (-3, 1, 0, 2), (3, 1, 0, 2),
                (-3, 2, 0, 2), (-3, 2, 0, 2), (-3, 2, 0, 2), (3, 2, 0, 2),
            ),
        ),
        ((0, 1, 1),),
        3,
    )

    # Each of nine leaves has three choices and one uncancelled weight.
    leaves = tuple(
        ((w, 5, 5, 5), (-w, 5, 5, 5), (w, 5, 5, 5))
        for w in (-3, 3, -3, 3, -3, 3, -3, 3, -3)
    )
    yield (
        "fanout_sign_parity",
        (((2, 5, 5, 5),),) + leaves,
        tuple((0, 1 + i % 3, 3 - i % 3) for i in range(len(leaves))),
        1,
    )
