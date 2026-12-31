"""When a root label is also a comparison key, the rows still matter."""


def _keys(k, *values):
    return tuple((0,) * k + (v,) + (0,) * (3 - k) for v in values)


def cases():
    # Repeated matches on both sides multiply, including identical rows.
    root = ((4, 2, 0, 0), (-3, 7, 0, 0), (4, -1, 0, 0), (4, 2, 0, 0), (99, 8, 0, 0))
    lots = ((4, 3, 0, 0), (-3, -5, 0, 0), (4, 3, 0, 0), (0, 1, 0, 0))
    expr = ("*", ("col", 0, 1), ("col", 1, 1))
    yield "duplicates", (root, lots), ((0, 0, "==", 0),), 0, expr

    # The label determines one child. A different field determines the other.
    root = ((1, 7, 10, 0), (2, 7, 20, 0), (3, 7, 40, 0), (1, -9, -4, 0))
    labels = ((1, 0, 0, 7), (2, 0, 0, -9))
    options = ((0, 3, 1, 0), (0, 5, 2, 0), (0, -2, 2, 0))
    edges = ((0, 1, "==", 3), (0, 0, "==", 2))
    expr = ("+", ("*", ("col", 0, 2), ("col", 2, 1)), ("col", 1, 0))
    yield "split", (root, labels, options), edges, 1, expr

    # A tied key belongs to the upper side only.
    root = _keys(2, 2, 1, 0, 1, 3)
    lower = _keys(1, 0, 1, 1, 2)
    upper = _keys(3, 0, 1, 1, 2)
    edges = ((0, 2, ">", 1), (0, 2, "<=", 3))
    yield "brackets", (root, lower, upper), edges, 2, ("-", ("col", 2, 3), ("col", 1, 1))

    # Several different labels select exactly the same child subsets.
    low, high = -1_000_000, 1_000_000
    root = _keys(3, 4, -1, 1, 0, 4, low, high, 10)
    lower = _keys(0, low, 10)
    upper = _keys(2, 10, high)
    edges = ((0, 3, ">=", 0), (0, 3, "<", 2))
    expr = ("*", ("col", 0, 3), ("-", ("col", 2, 2), ("col", 1, 0)))
    yield "gaps", (root, lower, upper), edges, 3, expr

    # Excluding one key can leave a nonempty group with zero total.
    root = _keys(0, 1, 0, -1, 0, 2)
    child = ((5, 0, 0, 0), (-5, 0, 0, 0), (7, 1, 0, 0))
    yield "exclude", (root, child), ((0, 0, "!=", 1),), 0, ("col", 1, 0)

    # The middle column is also a key downstream, but need not equal the root.
    root = _keys(1, 3, -2, 2, 0)
    middle = _keys(1, -1, 0, 0, 3, 7)
    leaf = ((4, -1, 0, 0), (1, 0, 0, 0), (2, 0, 0, 0), (-1, 3, 0, 0))
    edges = ((0, 1, "<=", 1), (1, 1, "==", 1))
    expr = ("*", ("-", ("col", 1, 1), ("col", 0, 1)), ("col", 2, 0))
    yield "relay", (root, middle, leaf), edges, 1, expr

    # The independent edge names the group column but imposes no comparison.
    tables = (_keys(2, 0, 1, 1, 2), _keys(2, 0, 1, 2), _keys(2, 0, 1, 1), _keys(2, 0, 0, 2))
    edges = ((0, 2, "*", 2), (0, 2, "==", 2), (1, 2, "==", 2))
    yield "independent", tables, edges, 2, -3

    # The same source can be joined on either equality or exclusion.
    rows = _keys(3, low, high) * 4
    edges = ((0, 3, "==", 3), (0, 3, "==", 3), (0, 3, "!=", 3))
    g = ("col", 0, 3)
    yield "extremes", (rows,) * 4, edges, 3, ("*", ("*", g, g), ("-", g, ("col", 3, 3)))
