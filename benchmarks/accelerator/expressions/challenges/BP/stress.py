"""Exact cancellation before, during and after tree joins."""


def _col(table, field):
    return "col", table, field


def _tree(op, parts):
    if len(parts) == 1:
        return parts[0]
    mid = len(parts) // 2
    return op, _tree(op, parts[:mid]), _tree(op, parts[mid:])


def _loop(x, y, z, high, low):
    return _tree("+", (("-", x, y), ("-", y, z), ("-", z, x), ("-", high, low)))


def cases():
    m = 1_000_000

    # Exactly 48 leaves. Both powers must keep the original row association.
    rows = ((m, m - 1, 2, -5), (1 - m, -m, -2, -5),
            (m, m, 7, 9), (2 - m, -m, -3, 0))
    diff = "-", _col(0, 0), _col(0, 1)
    z = _col(0, 2)
    expr = _tree("*", (diff,) * 6)
    for _ in range(26):
        expr = "*", expr, z
    expr = "*", expr, _tree("*", (z,) * 10)
    yield "deep", (rows,), (), 3, expr

    # Two sign reversals and a permutation leave the second product unchanged.
    root = ((4, 1, 9, 4), (-2, 2, 5, 3), (4, 1, 10, 11), (7, 4, -1, 0))
    mid = ((1, 2, 5, 11), (1, 3, 9, 12), (2, 3, 1, 1), (3, 1, 0, 7))
    end = ((2, 7, 0, 5), (3, 6, 1, 9), (3, 6, 1, 9), (4, 7, 0, 9))
    a = "-", _col(0, 2), _col(1, 1)
    b = "+", _col(2, 0), _col(0, 0)
    c = "-", _col(1, 2), _col(2, 1)
    d = "+", _col(0, 3), _col(2, 3)
    e = "-", _col(1, 3), _col(2, 2)
    lhs = _tree("*", (a, b, c, d, e))
    rhs = _tree("*", (("-", e[2], e[1]), d, ("-", c[2], c[1]), b, a))
    yield "permuted", (root, mid, end), ((0, 1, "==", 0), (1, 1, "<", 0)), 0, ("-", lhs, rhs)

    # A threshold of two gives signed choices +1 and -1. Three adds another +1.
    root = ((2, 0, 0, 8), (3, 0, 0, -8))
    branch = ((m, m - 1, 1, 0), (m - 1, m, 2, 0), (m, m - 1, 3, 0))
    tables = (root,) + (branch,) * 6 + (((1, 0, 0, 0),) * 2,)
    edges = ((0, 0, ">=", 2),) * 6 + ((0, 1, "*", 1),)
    factors = tuple(("-", _col(i, 0), _col(i, 1)) for i in range(1, 7))
    yield "threshold", tables, edges, 3, _tree("*", factors)

    # Squaring before summation retains cross terms within the selected rows.
    root = ((m, -m, 5, -5), (m, -m, 5, -4), (m, -m, 6, -6))
    child = ((m, -m, 5, -5), (m, -m, 6, -5), (m, -m, 6, -5), (m, -m, 4, -5))
    sums = tuple(_tree("+", tuple(_col(i, j) for j in range(4))) for i in range(2))
    delta = "-", sums[0], sums[1]
    yield "square", (root, child), ((0, 2, "!=", 2),), 3, ("*", delta, delta)

    # Three differences of squares. One group cancels only across matches.
    root = ((m, m - 1, 0, -4), (m - 1, m, 1, 2), (m, m, 2, 5))
    left = ((m, m - 1, 0, 7), (m - 1, m, 1, 5), (m, m - 1, 2, 99))
    right = ((4, 3, 0, 1), (3, 2, 1, 2), (2, 1, 2, 3), (2, 1, 2, 3))
    factors = tuple(("*", ("+", x, y), ("-", x, y))
                    for x, y in ((_col(i, 0), _col(i, 1)) for i in range(3)))
    edges = ((0, 2, "<=", 2), (0, 2, "==", 2))
    yield "conjugate", (root, left, right), edges, 3, _tree("*", factors)

    # The three interior tables disappear from both sums but constrain the paths.
    tables = (
        ((0, 10, 20, -5), (1, 12, 19, 4), (2, 7, 0, -9)),
        ((0, m, -m, 0), (0, -1, 1, 0), (1, 6, 2, 0)),
        ((0, -m, m, 0), (1, 0, 0, 0), (1, 0, 0, 0)),
        ((0, 100, 1, 0), (1, 3, 4, 0)),
        ((0, 9, 18, 0), (0, 11, 19, 0), (1, 15, 20, 0)),
    )
    edges = tuple((i, 0, "==", 0) for i in range(4))
    paths = tuple(_tree("+", tuple(("-", _col(i, j), _col(i + 1, j))
                                   for i in order))
                  for j, order in ((1, (0, 1, 2, 3)), (2, (1, 3, 0, 2))))
    yield "telescope", tables, edges, 3, ("*", paths[0], paths[1])

    # The determinant p*p - (p-1)*(p+1) is exactly one.
    root = tuple((p, p - 1, p + 1, label) for p, label in ((1 - m, 2), (0, 9), (m - 1, -1)))
    child = ((7, -5, 1 - m, 0), (m - 1, -m, 0, 0), (-m, m, 0, 0), (m, 1 - m, m - 1, 0))
    p = _col(0, 0)
    determinant = "-", ("*", p, p), ("*", _col(0, 1), _col(0, 2))
    pair = "+", _col(1, 0), _col(1, 1)
    expr = "*", determinant, _tree("*", (pair,) * 5)
    yield "unit", (root, child), ((0, 0, ">", 2),), 3, expr

    # Both cycles telescope to constants, so every accepted triple contributes -1.
    root = ((-4, 0, 1, m), (7, 2, 5, -m), (7, 1, 4, 42))
    left = ((0, -m, 5, 3), (0, -m, 5, 3), (1, 9, 2, 4), (2, 6, 7, 0))
    right = ((1, 3, -1, 3), (3, 4, 0, 1), (3, 7, 1, -2), (5, m, 3, 5))
    a = _loop(_col(0, 3), _col(1, 1), _col(2, 2), m, m - 1)
    b = _loop(_col(2, 1), _col(0, 1), _col(1, 3), m - 1, m)
    edges = ((0, 1, "!=", 0), (0, 2, ">=", 0))
    yield "constant", (root, left, right), edges, 0, ("*", a, b)
