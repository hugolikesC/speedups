"""Small tree joins that distinguish key support from row ownership."""


def cases():
    # Changing only the owner of the last edge changes which leaf can survive.
    shared = (
        ((2, -10, 101, -11), (3, 20, 202, 22)),
        ((5, -10, 303, 0), (7, 20, 404, 0)),
        ((-2, 0, 0, 101), (3, 0, 0, 404)),
    )
    yield "fork_owns_leaf", shared, ((0, 1, 1), (0, 2, 3)), 3
    yield "chain_owns_leaf", shared, ((0, 1, 1), (1, 2, 3)), 3

    # Tables 3 and 4 use the same column numbers on different parents.
    # Table 5 returns to the first branch after the second has been visited.
    yield (
        "interleaved_owners",
        (
            ((1, 11, 21, -9), (-2, 12, 22, 5), (3, 11, 22, 17)),
            ((2, 11, 101, 201), (3, 12, 102, 202)),
            ((5, 21, 301, 401), (-1, 22, 302, 402)),
            ((7, 901, 902, 101),),
            ((11, 903, 904, 302),),
            ((-2, 201, 905, 906),),
        ),
        ((0, 1, 1), (0, 2, 1), (1, 2, 3), (2, 2, 3), (1, 3, 1)),
        3,
    )

    # Removing key 99 shifts the parent positions. The two children then
    # select overlapping but different subsets of the remaining rows.
    yield (
        "shifted_parent_rows",
        (
            ((2, 7, 0, 60), (-5, 8, 0, 70), (1, 9, 0, 80)),
            (
                (7, 99, 11, 20),
                (1, 7, 12, 21),
                (-3, 8, 13, 22),
                (2, 7, 14, 23),
                (6, 8, 15, 24),
                (8, 9, 16, 25),
            ),
            ((3, 14, 0, 0), (1, 13, 0, 0), (1, 16, 0, 0)),
            ((5, 0, 23, 0), (-1, 0, 22, 0), (4, 0, 24, 0)),
        ),
        ((0, 1, 1), (1, 2, 1), (1, 3, 2)),
        3,
    )

    # Each child separately supports incoming key 42, on different rows.
    yield (
        "split_witnesses",
        (
            ((2, 42, 666, -2),),
            ((1, 42, 1, 2), (1, 42, 3, 4)),
            ((5, 1, 0, 0),),
            ((7, 0, 0, 4),),
        ),
        ((0, 1, 1), (1, 2, 1), (1, 3, 3)),
        3,
    )

    # The final key 90 traces back to root key 91 across several columns.
    # A second child of the root intervenes between tables 1 and 3.
    yield (
        "late_reversal",
        (
            ((1, 90, 1, -1), (3, 91, 2, 12)),
            ((2, 10, 0, 90), (-2, 11, 0, 91)),
            ((7, 90, 0, 0), (5, 91, 0, 0)),
            ((3, 20, 10, 0), (4, 21, 11, 0)),
            ((1, 0, 30, 20), (2, 0, 31, 21)),
            ((1, 30, 40, 0), (1, 31, 41, 0)),
            ((1, 0, 50, 40), (-1, 0, 51, 41)),
            ((1, 60, 0, 50), (-1, 61, 0, 51)),
            ((1, 70, 60, 0), (1, 71, 61, 0)),
            ((1, 0, 80, 70), (1, 0, 81, 71)),
            ((1, 80, 0, 91), (1, 81, 0, 90)),
            ((-3, 90, 0, 0),),
        ),
        (
            (0, 1, 3),
            (0, 1, 1),
            (1, 1, 2),
            (3, 1, 3),
            (4, 2, 1),
            (5, 2, 3),
            (6, 2, 3),
            (7, 1, 2),
            (8, 1, 3),
            (9, 2, 1),
            (10, 3, 1),
        ),
        3,
    )

    # An upstream weight sum can vanish while the rows still support
    # their children. Preserve multiplicity in both generations.
    yield (
        "zero_weight_support",
        (
            ((5, 17, 0, -10), (2, 18, 0, 50)),
            ((1, 17, -5, 0), (1, 17, -5, 0), (-2, 17, -5, 0), (0, 18, 12, 0)),
            ((-2, 0, -5, 0), (-2, 0, -5, 0), (3, 0, 12, 0)),
            ((1, 0, 0, -5), (2, 0, 0, 12)),
        ),
        ((0, 1, 1), (1, 2, 2), (1, 2, 3)),
        3,
    )

    # Only original positions 0 and 31 can survive the last two edges.
    low, high = -(1 << 31), (1 << 31) - 1
    yield (
        "opposite_mask_ends",
        (
            ((-3, 0, low, 1), (5, 0, high, -1)),
            tuple((1, i - 15, high if i % 2 else low, 1000 + i) for i in range(32)),
            ((7, 1, 0, 0), (11, -1, 0, 0)),
            ((2, 0, 0, 16), (-1, 0, 0, -15)),
            ((3, 1000, 0, 0), (-1, 1031, 0, 0)),
        ),
        ((0, 2, 2), (0, 3, 1), (1, 1, 3), (1, 3, 1)),
        2,
    )
