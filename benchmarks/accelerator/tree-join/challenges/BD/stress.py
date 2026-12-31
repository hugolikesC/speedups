"""Pairs of join trees differing only in two parent column choices."""


def _pair(label, tables, edges, group, first, second):
    yield label, tables, edges, group
    i, j = first - 1, second - 1
    p, a, b = edges[i]
    q, x, y = edges[j]
    swapped = (edges[:i] + ((p, x, b),) + edges[i + 1:j]
               + ((q, a, y),) + edges[j + 1:])
    yield label + "_swapped", tables, swapped, group


def cases():
    # Both parent columns contain -1 and -2. Only one row has equal keys.
    tables = (
        ((1, -1, -2, 10), (2, -2, -1, 20), (3, -1, -1, 30)),
        ((2, -1, -2, 1), (2, -1, -2, 1), (-3, -2, -1, 1)),
        ((5, -2, 1, -1), (-1, -1, 1, -2), (3, -1, 1, -2)),
        ((-1, -2, -1, 1), (2, -1, -2, 1)),
    )
    edges = ((0, 1, 1), (0, 2, 3), (0, 1, 2))
    yield from _pair("negative_keys", tables, edges, 3, 1, 2)

    # The group column is also a join key. Swapping changes cancellation
    # without changing any group count. A zero-weight row still qualifies.
    tables = (
        ((1, 5, 7, 0), (-1, 5, 8, 0), (0, 7, 5, 0), (3, 8, 5, 0)),
        ((2, 7, 5, 8), (3, 8, 7, 5), (-1, 5, 8, 7)),
        ((4, 7, 5, 8), (1, 8, 7, 5), (1, 5, 8, 7)),
        ((3, 8, 7, 5), (2, 5, 8, 7)),
    )
    edges = ((0, 1, 2), (0, 2, 2), (0, 1, 3))
    yield from _pair("group_key", tables, edges, 1, 1, 2)

    # The internal table sends column three upwards and also uses it twice
    # below. One other branch at the root uses the group column.
    low, high = -(2**31), 2**31 - 1
    tables = (
        ((2, 0, low, high), (3, 0, high, low), (1, 0, high, high), (4, 0, 0, low)),
        ((1, high, 0, low), (2, low, 0, high), (3, high, 0, high), (4, low, 0, low)),
        ((5, high, low, 0), (-1, low, high, 0)),
        ((2, high, low, 0),),
        ((-3, high, high, low),),
        ((1, 1, low, high), (4, 1, high, low), (4, 1, high, low)),
    )
    edges = ((0, 2, 3), (0, 3, 1), (1, 3, 1), (1, 1, 3), (1, 3, 2))
    yield from _pair("internal_extremes", tables, edges, 3, 3, 4)

    # All three immediate children have both keys before the grandchildren
    # restrict them. The middle child stays on column three in both cases.
    tables = (
        ((2, 91, 0, 1), (-1, -91, 1, 0), (3, 91, 1, 0)),
        ((2, 0, 8, 1), (-3, 1, 9, 0)),
        ((7, 99, 0, 1), (-2, 99, 1, 0)),
        ((4, 1, 7, 0), (5, 0, 6, 1)),
        ((3, 1, 8, 0),),
        ((-1, 0, 1, 6), (-1, 0, 1, 6)),
        ((1, 1, 0, 1),),
    )
    edges = ((0, 2, 1), (0, 3, 2), (0, 3, 3),
             (1, 2, 2), (3, 2, 3), (2, 3, 1))
    yield from _pair("descendant_veto", tables, edges, 1, 1, 3)
