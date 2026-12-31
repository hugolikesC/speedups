"""Small exact joins with negative weights and disappearing totals."""


def cases():
    # An unmatched zero parent must disappear. Two matched copies must stay.
    yield "zero_parent", (
        ((0, -4, -9, 7), (0, -4, -9, 7), (-3, 2, 6, -1), (0, 88, -20, 7)),
        ((2, 99, -4, 0), (2, 99, -4, 0), (-1, 55, -4, 0), (4, 1, 2, 0)),
    ), ((0, 1, 2),), 2

    # The zero-weight intermediary still constrains both descendants.
    yield "zero_bridge", (
        ((7, -1, 6, 8), (3, 0, 3, 7), (-4, 1, 5, 6)),
        ((0, 8, 40, 5), (0, 8, 41, 4), (-2, 7, 41, 5), (0, 6, 42, 5)),
        ((4, 0, 40, 0), (3, 0, 40, 0), (2, 0, 41, 0)),
        ((2, 0, 0, 5), (-1, 0, 0, 5)),
    ), ((0, 3, 1), (1, 2, 2), (1, 3, 3)), 1

    # A cancelled branch supplies four of the six matches in group zero.
    yield "mixed_siblings", (
        ((3, 0, 11, 20), (-2, 0, 12, 20), (5, 1, 11, 23)),
        ((4, 11, 9, 8), (-4, 11, 7, 8), (2, 12, 0, 0)),
        ((5, 0, 0, 20), (-2, 0, 0, 20), (-1, 0, 0, 23)),
    ), ((0, 2, 1), (0, 3, 3)), 1

    # Every middle key initially sums to zero. The last table changes two.
    yield "premature_cancellation", (
        ((1, 11, 4, -7), (1, 22, 4, 3), (-1, 33, 4, 1)),
        ((5, 11, 1, 0), (-5, 11, 2, 0), (2, 22, 1, 0),
         (-2, 22, 3, 0), (7, 33, 1, 0), (-7, 33, 1, 0)),
        ((1, 0, 0, 1), (1, 0, 0, 2), (1, 0, 0, 2)),
    ), ((0, 1, 1), (1, 2, 3)), 3

    # Two opposite products exceed the range of consecutive binary64 integers.
    a, b = 2**27 + 1, 2**26 + 1
    yield "wide_remainder", (
        ((b, 7, 0, -5),),
        ((a, 7, 0, 0), (-1, 7, 0, 0), (-a, 7, 0, 0)),
    ), ((0, 1, 1),), 3

    low, high = -(2**31), 2**31 - 1
    yield "odd_negative", (
        ((-high, low, -2, high),),
        ((2**23 - 1, 0, high, 0), (0, 0, high, 0)),
    ), ((0, 3, 2),), 1

    # Three siblings share the grouping key. All three must match.
    yield "shared_group_key", (
        ((3, 0, low, 0), (-1, 0, low, 1), (-4, 0, high, 1), (5, 0, 0, 0)),
        ((1, low, 0, 0), (2, low, 0, 0), (0, high, 0, 0), (4, 0, 0, 0)),
        ((-1, 0, 0, low), (-1, 0, 0, low), (1, 0, 0, high), (3, 0, 0, high)),
        ((2, 0, low, 8), (-3, 0, high, 5)),
    ), ((0, 2, 1), (0, 2, 3), (0, 2, 2)), 2

    # Duplicate rows multiply counts without changing individual signs.
    roots = ((1, 7, -1, 7), (-1, 7, -1, 7), (0, 7, 0, 7), (-1, 7, 3, 7))
    unit = (1, 7, 7, 7)
    pair = (unit, unit)
    tables = (roots, (unit,) * 4) + (pair,) * 10
    edges = ((0, 1, 1), (0, 3, 2)) + tuple((i - 1, 3, 1) for i in range(3, 12))
    yield "deep_fanout", tables, edges, 2
