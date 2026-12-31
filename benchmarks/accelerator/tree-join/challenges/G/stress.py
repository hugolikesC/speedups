"""Distinguish absent groups from matches with no net weight."""


def cases():
    lo, hi = -2147483648, 2147483647
    zero = (0, 0, 0, 0)

    root = (zero, (0, -1, 3, 3), zero)
    yield "isolated_zero", (root,), (), 1

    # One final key changes. Every weight stays zero.
    prefix = ((zero,), ((0, 0, 13, 0),) * 2)
    edges = ((0, 2, 1), (1, 2, 3))
    yield "broken_zero_path", prefix + (((0, 0, 0, 12),),), edges, 3
    yield "complete_zero_path", prefix + (((0, 0, 0, 13),),), edges, 3

    root = ((0, 1, 2, 3), (0, 3, 2, -3))
    tables = (root, ((0, 0, 2, 0),), ())
    yield "empty_side", tables, ((0, 2, 2), (0, 1, 1)), 3

    # The minimum label has no match. Label zero has three zero products.
    tables = (
        ((3, 10, 0, 1), (0, 11, 0, 9), (-2, 12, hi, 1),
         (4, 13, lo, 1), (0, 14, -5, 1)),
        ((0, 1, 1, 10), (0, 1, 1, 10), (3, 1, 1, 11),
         (-4, 1, 1, 12), (0, 1, 1, 14)),
    )
    yield "zero_or_missing", tables, ((0, 1, 3),), 2

    # Different rows of label 7 match different siblings. Neither matches both.
    tables = (
        ((1, 1, 7, 0), (1, 2, 7, 0)) + ((0, 3, 0, 0),) * 2,
        ((1, 0, 1, 0),) + ((0, 0, 3, 0),) * 3,
        ((-1, 0, 0, 2),) + ((0, 0, 0, 3),) * 2,
    )
    yield "disjoint_siblings", tables, ((0, 1, 2), (0, 1, 3)), 2

    tables = (
        ((5, 17, 0, lo), (0, 18, 0, 0), (0, 19, 0, 4), (-3, 20, 0, 7)),
        ((2, 17, 1, 0), (-2, 17, 1, 0), (6, 18, 2, 0),
         (0, 19, 3, 0), (0, 20, 4, 0), (4, 20, 4, 0)),
        ((7, 1, 0, 0), (-1, 2, 0, 0), (-2, 4, 0, 0)),
    )
    yield "cancellation_and_zero", tables, ((0, 1, 1), (1, 2, 1)), 3

    # Both end tables also contain key 1, absent from every interior table.
    pair = (zero, zero)
    tables = (pair + ((0, 1, 1, 1),),) + (pair,) * 10 + (pair + ((1, 1, 1, 1),),)
    edges = tuple((i - 1, 1 + i % 3, 1 + (i + 1) % 3) for i in range(1, 12))
    yield "deep_zero_fanout", tables, edges, 1
