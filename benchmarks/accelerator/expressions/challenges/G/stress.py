"""Signed boundary keys, physical duplicates and comparison direction."""


def cases():
    low, high = -1_000_000, 1_000_000

    # Two identical parent rows meet two identical child rows exactly at -1.
    tables = (
        ((5, 99, -1, -8), (1, 44, low, -10), (-2, 55, 0, 3),
         (5, 99, -1, -8), (0, 77, high, 9)),
        ((-1, 0, 4, 9), (low, 0, 2, 9), (0, 0, 7, 9),
         (-1, 0, 4, 9), (-2, 0, -3, 9), (high, 0, 1, 9)),
    )
    expr = ("+", ("col", 1, 2), ("col", 0, 0))
    yield "less", tables, ((0, 2, "<", 0),), 3, expr
    yield "atmost", tables, ((0, 2, "<=", 0),), 3, expr

    # The two minimum keys have opposite contributions and a positive count.
    tables = (
        ((high, 3, 5, 12), (low, -2, -11, 8), (-3, -1, 2, 1), (-4, 2, -6, 9)),
        ((6, 0, 0, low), (5, 0, 0, -4), (-2, 0, 0, -1),
         (-6, 0, 0, low), (3, 0, 0, high), (5, 0, 0, -4)),
    )
    expr = ("*", ("col", 0, 1), ("col", 1, 0))
    yield "greater", tables, ((0, 0, ">", 3),), 2, expr
    yield "atleast", tables, ((0, 0, ">=", 3),), 2, expr

    # A missing key excludes nothing. A repeated key excludes the entire tie.
    tables = (
        ((-1, -1, 10, 3), (-7, -3, -2, 0), (2, 0, 1, 2)),
        ((1, -3, -1, 0), (1, -3, -1, 0), (0, 5, 0, 8), (-1, 4, -4, -3)),
    )
    y = ("col", 1, 1)
    expr = ("+", ("col", 0, 2), ("*", y, y))
    yield "exclude", tables, ((0, 1, "!=", 2),), 0, expr

    # The two rows labeled -9 use different cutoffs for both siblings.
    tables = (
        ((0, -9, -3, 1), (0, -9, -1, 2), (0, -2, -2, -3),
         (0, 5, -4, 1), (0, 6, 0, 2)),
        ((-3, 2, 0, 0), (-2, 3, 0, 0), (-3, 2, 0, 0)),
        ((1, 0, -2, 0), (-4, 0, -1, 0), (1, 0, -2, 0)),
    )
    expr = ("*", ("+", ("col", 0, 3), ("col", 1, 1)), ("col", 2, 0))
    yield "fork", tables, ((0, 2, ">=", 0), (0, 2, "<=", 2)), 1, expr

    # Only some rows tied at -2 can extend through the equality edge.
    tables = (
        ((0, -2, 0, -1), (0, -3, 0, -8), (0, -1, 0, 2), (0, 0, 0, 4)),
        ((-4, 3, 1, -2), (-5, 5, 2, -2), (-4, 3, 1, -2),
         (-6, -1, 0, -1), (-9, 8, 0, 0)),
        ((2, -4, 0, 0), (3, -6, 0, 0), (-2, -4, 0, 0)),
    )
    delta = ("-", ("col", 1, 1), ("col", 2, 0))
    yield "chain", tables, ((0, 1, "<=", 3), (1, 0, "==", 1)), 3, ("*", delta, delta)

    # A free edge leaves the exclusion inside its child branch in force.
    tables = (
        ((low, 0, 0, 3), (0, 0, 0, 2), (low, 0, 0, -3)),
        ((-1, 1, 0, 0), (-1, 1, 0, 0), (0, -2, 0, 0)),
        ((-1, 2, 0, 0), (-1, 2, 0, 0), (0, 1, 0, 0), (1, 4, 0, 0)),
    )
    expr = ("*", ("col", 0, 3), ("-", ("col", 1, 1), ("col", 2, 1)))
    yield "independent", tables, ((0, 0, "*", 0), (1, 0, "!=", 0)), 0, expr
