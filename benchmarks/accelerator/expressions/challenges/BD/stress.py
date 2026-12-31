"""Small join trees whose polynomial terms share only part of a signature."""


def _c(table, column):
    return "col", table, column


def _mul(*factors):
    value = factors[0]
    for factor in factors[1:]:
        value = ("*", value, factor)
    return value


def _power(x, n):
    if n == 1:
        return x
    half = _power(x, n // 2)
    square = _mul(half, half)
    return _mul(x, square) if n % 2 else square


def cases():
    # Every term mentions both rows but pairs different columns.
    root = ((-1, 2, 5, 2), (-1, 2, 5, 2), (-1, 1, -2, 2), (4, 1, 4, 4))
    child = ((2, 1, 3, 0), (2, 0, -5, 0), (1, 2, -3, 0), (1, 2, -3, 0))
    x, u, y, v = _c(0, 2), _c(0, 3), _c(1, 1), _c(1, 2)
    expr = ("-", ("+", _mul(x, y), _mul(v, u)), ("+", _mul(x, v), _mul(y, u)))
    yield "crossed", (root, child), ((0, 1, "==", 0),), 0, expr

    # Identical variable sets, with the squared factor moving between rows.
    root = ((0, 2, 0, 3), (0, -1, 1, -2))
    child = ((2, 1, 0, 3), (3, 1, 0, 2), (-2, 0, 0, 1), (-2, 0, 0, 1))
    q, x, y = _c(0, 1), _c(1, 0), _c(1, 3)
    expr = ("+", _mul(q, ("-", _mul(x, y, x), _mul(y, x, y))), _mul(q, x, q, y))
    yield "powers", (root, child), ((0, 2, "!=", 1),), 3, expr

    # Some terms skip one sibling, others need both.
    root = ((1, 2, 5, 1), (2, 1, -3, 2), (2, 2, 5, -1))
    left = ((2, 1, 0, 1), (3, -1, 0, 2), (4, 2, 0, 2))
    right = ((1, 2, 0, 0), (2, 4, 0, 1), (1, -1, 0, 2))
    x, y, u, v = _c(1, 0), _c(1, 1), _c(2, 0), _c(2, 1)
    expr = ("+", _mul(("+", x, u), ("-", y, v)),
            _mul(_c(0, 3), ("-", _mul(x, v), _mul(y, u))))
    edges = ((0, 0, "<=", 3), (0, 1, ">", 3))
    yield "siblings", (root, left, right), edges, 2, expr

    # Equality makes t and k interchangeable only on valid selections.
    root = ((1, 0, 3, 0), (2, 0, -1, 0), (2, 2, 2, 0))
    mid = ((2, 1, 1, 4), (-1, 1, 3, 2), (3, 2, -2, 5))
    child = ((2, 0, 2, 3), (4, 0, 4, -2), (2, 0, 5, 1), (3, 0, 5, -2))
    leaf = ((1, 3, 0, 0), (-2, 4, 0, 0), (5, 5, 0, 0), (0, 2, 0, 0))
    x, a, t, k, v, z = _c(0, 2), _c(1, 0), _c(1, 3), _c(2, 2), _c(2, 3), _c(3, 0)
    first = _mul(("-", _mul(x, t), _mul(a, k)), ("+", v, z))
    second = _mul(("-", _mul(x, k), _mul(t, a)), ("-", v, z))
    expr = ("+", ("+", first, second), _mul(a, z))
    edges = ((0, 0, "==", 1), (1, 3, "==", 2), (2, 0, "<", 1))
    yield "nested", (root, mid, child, leaf), edges, 1, expr

    # The 32nd power can carry into the adjacent field in a narrow encoding.
    prefix = ((0, 2, 7, 0), (1, 4, -8, 0))
    leaf = ((0, 0, 2, -1), (1, 0, 3, 2), (1, 0, 3, 2))
    x, y = _c(7, 2), _c(7, 3)
    expr = _mul(("-", _power(x, 32), y), _power(y, 15))
    edges = tuple((i, 0, "==", 0) for i in range(6)) + ((6, 0, ">=", 0),)
    yield "degree", (prefix,) * 7 + (leaf,), edges, 0, expr

    # Six interleaved binomials make 64 distinct full products.
    tables = tuple(((0, 1 + i, 0, 2), (0, 4 + i, 9, -1),
                    (1, -3 + i, 0, 1), (1, 2 + i, -9, -4)) for i in range(6))
    edges = ((0, 0, "==", 0), (0, 0, "!=", 0), (1, 0, "==", 0),
             (1, 0, "!=", 0), (2, 0, "==", 0))
    expr = _mul(*(("-" if i % 2 else "+", _c(i, 1), _c(i, 3))
                  for i in (4, 1, 3, 0, 5, 2)))
    yield "lattice", tables, edges, 0, expr

    # A zero sum of p leaves a nonzero sum of p*q in the same component.
    root = ((-1, 2, 3, 0), (-1, 4, 3, 1), (2, -2, 5, 0))
    child = ((0, -3, 1, 0), (1, 0, 2, 1), (0, 1, 4, 0))
    first = ((1, -2, 0, 0), (2, 4, 0, 0))
    second = ((2, 3, 0, 0), (3, -2, 0, 0))
    free = ((2, 1, 0, 0), (1, -3, 0, 0), (1, -3, 0, 0))
    x, y, p, q, z, w = _c(0, 1), _c(1, 1), _c(2, 1), _c(3, 1), _c(4, 0), _c(4, 1)
    one = _mul(("+", _mul(x, p), _mul(y, q)), z)
    two = _mul(("-", x, y), p, q)
    expr = ("+", ("+", one, two), _mul(("+", x, y), w))
    edges = ((0, 3, "==", 0), (0, 2, "*", 0), (2, 0, "<", 0), (1, 1, "*", 0))
    yield "islands", (root, child, first, second, free), edges, 0, expr

    # The two differently ordered expansions cancel, but matches still count.
    root = ((1, 1_000_000, 7, 4), (1, -2, -3, 2), (-1, 1, 2, 4))
    child = ((1, 4, 1, 0), (2, -1_000_000, 1, 0), (4, 3, 2, 1))
    leaf = ((1, 8, 0, 0), (1, 8, 0, 0), (2, 9, 0, 0))
    x, y, u, v = _c(0, 1), _c(1, 1), _c(2, 1), _c(0, 2)
    compact = _mul(("+", x, y), ("-", u, v))
    expanded = ("+", ("-", _mul(u, x), _mul(y, v)), ("-", _mul(u, y), _mul(v, x)))
    expr = _mul(("-", compact, expanded), ("+", _mul(x, u), -1_000_000))
    edges = ((0, 3, ">=", 0), (1, 2, "!=", 0))
    yield "vanish", (root, child, leaf), edges, 0, expr
