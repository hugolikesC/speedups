"""Tree joins where one branch accepts every parent key."""


def cases():
    low = -(1 << 31)
    high = (1 << 31) - 1
    fork = ((0, 1, 1), (0, 2, 2))

    # The last table matches every root. Its duplicate still counts twice.
    yield "constant_key", (
        ((2, 5, 0, 11), (7, 6, 0, 12)),
        ((3, 5, 1, 6), (-1, 5, 2, 6)),
        ((4, 6, 0, 6), (4, 6, 0, 6), (-2, 7, 0, 5)),
    ), fork, 3

    yield "zero_multiplier", (
        ((5, -1, 4, high), (-3, -1, 4, low)),
        ((2, -1, 0, 0), (9, 0, 0, 0)),
        ((1, 8, 4, 2), (-1, 0, 4, 1), (0, 2, 4, 3)),
    ), fork, 3

    # The two root columns have identical separate histograms across the pair.
    selective = ((2, 1, 0, 0), (-1, 1, 0, 0), (3, 2, 0, 0))
    covered = ((5, 0, -2, 0), (2, 0, 5, 0), (0, 0, 5, 0), (-1, 0, 5, 0))
    yield "paired_keys", (
        ((1, 1, -2, 7), (1, 2, 5, 7), (1, 3, 5, 7)),
        selective,
        covered,
    ), fork, 3
    yield "exchanged_keys", (
        ((1, 1, 5, 7), (1, 2, 5, 7), (1, 3, -2, 7)),
        selective,
        covered,
    ), fork, 3

    # The descendant matches a row whose own parent key is absent.
    yield "only_orphan_survives", (
        ((3, 1, 17, -3), (-4, 2, 17, 0)),
        ((1, 1, 11, 7), (2, 2, 12, 8), (9, 3, 13, 9)),
        ((1, 13, 17, 0), (1, 11, 17, 0)),
        ((2, 0, 0, 13),),
    ), fork + ((1, 2, 3),), 3

    # The first child's second key has no equality with the root's first key.
    yield "independent_descendants", (
        ((-1, 1, 17, 4), (4, 2, 17, 1)),
        ((3, 17, 1, 0), (2, 17, 2, 0), (-1, 17, 3, 0)),
        ((-2, 0, 1, 0),),
        ((2, 1, 0, 0), (5, 2, 0, 0), (-1, 2, 0, 0), (0, 3, 0, 0)),
    ), ((0, 2, 1), (0, 1, 2), (1, 2, 1)), 3

    # The group label also serves as the join key for both children.
    yield "shared_label", (
        ((2, high, 0, 0), (5, low, 0, 0), (-1, 0, 0, 0)),
        ((1, 0, 0, low), (2, 0, 0, high)),
        ((-3, low, 0, 0), (-3, low, 0, 0), (0, high, 0, 0),
         (7, high, 0, 0), (99, 0, 0, 0)),
    ), ((0, 1, 3), (0, 1, 1)), 1

    yield "repeated_subtrees", (
        ((1, 1, 8, -2), (2, 1, 8, 5), (-1, 2, 8, 11)),
        ((2, 1, 0, 0),) * 2,
        ((1, 8, 8, 0),) * 5,
        ((-1, 0, 0, 8),) * 19,
        ((1, 0, 8, 1),) * 32,
    ), fork + ((0, 2, 3), (2, 1, 2)), 3
