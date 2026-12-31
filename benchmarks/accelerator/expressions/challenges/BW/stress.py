"""Exact signed products, cancellation and physical multiplicity."""


def _col(i, k):
    return ("col", i, k)


def _product(factors):
    if len(factors) == 1:
        return factors[0]
    mid = len(factors) // 2
    return ("*", _product(factors[:mid]), _product(factors[mid:]))


def _power(x, degree):
    return _product((x,) * degree)


def cases():
    m = 1000000

    # Hit both signs at the signed and unsigned 64-bit cutoffs.
    limits = tuple((x, 0, 0, 0) for x in (65536, -32768, -65536, 32768))
    yield "threshold", (limits,), (), 0, _product((_col(0, 0), 65536, 65536, 65536))

    # Exactly 48 leaves at a maximum depth of 32 nodes.
    x = _col(0, 2)
    power = _power(x, 22)
    for _ in range(26):
        power = ("*", power, x)
    rows = ((0, 0, -m, 9), (1, 2, 1 - m, -9), (0, 0, m, 9))
    yield "deep", (rows,), (), 3, power

    # An odd power makes two enormous contributions cancel around a unit.
    roots = ((3, -5, -11, 0), (4, 5, 5, 0), (9, 99, 2, 0))
    rows = ((m, 3, 0, 0), (1, 3, 0, 0), (-m, 3, 0, 0),
            (m, 4, 0, 0), (-m, 4, 0, 0))
    expr = ("*", _col(0, 2), _power(_col(1, 0), 31))
    yield "residual", (roots, rows), ((0, 0, "==", 1),), 1, expr

    # A strict prefix and an inclusive suffix meet at the same parent key.
    roots = ((0, -7, 1, 0), (0, -1, 2, 0), (0, 4, 3, 0), (0, 9, 4, 0))
    lower = ((1, 0, 0, m), (1, 0, 0, -m), (2, 0, 0, m // 2), (3, 0, 0, 2))
    upper = ((0, m, 2, 0), (0, -m, 3, 0), (0, 1, 4, 0))
    expr = ("*", _power(_col(1, 3), 9), _power(_col(2, 1), 7))
    yield "twosides", (roots, lower, upper), ((0, 2, ">", 0), (0, 2, "<=", 2)), 1, expr

    # Excluding one key from a total of one can restore either enormous sign.
    roots = tuple((m, 0, k, 0) for k in (1, 0, 2, -1))
    rows = ((-1, m, 0, 0), (0, -m, 0, 0), (1, 1, 0, 0))
    expr = ("*", _power(_col(0, 0), 5), _power(_col(1, 1), 7))
    yield "exclude", (roots, rows), ((0, 2, "!=", 0),), 2, expr

    # At key 2 both column sums vanish, but every within-row product is negative.
    roots = ((2, m, 0, 1), (2, -m, 0, 1), (3, m, 0, 3))
    rows = ((-2, 2, 1, 0), (m, -m, 2, 0), (-m, m, 2, 0))
    extra = ((1, 2, 0, 0), (0, 9, 3, 0))
    edges = ((0, 3, "<", 2), (1, 0, "*", 1))
    xy = ("*", _col(1, 0), _col(1, 1))
    expr = ("*", _power(_col(0, 1), 2), _power(xy, 5))
    yield "withinrow", (roots, rows, extra), edges, 0, expr

    # Each nonroot determinant is exactly one. Distribution creates 64 terms.
    roots = ((m - 1, m - 1, m - 2, m), (m - 2, m, m - 1, m - 1), (m, m, -m, m))
    children = tuple(tuple((a, a, a - 1, a + 1) for a in range(m - 20 + i, m - 16 + i))
                     for i in range(5))
    factors = tuple(("-", ("*", _col(i, 0), _col(i, 1)), ("*", _col(i, 2), _col(i, 3)))
                    for i in range(6))
    yield "determinants", (roots,) + children, ((0, 0, "*", 0),) * 5, 0, _product(factors)

    # All seven joins hold for every physical choice. Exactly one factor is negative.
    tables = tuple(((i, 7, i - m if i == 4 else m - i, -3),) * (4 if i < 4 else 2)
                   for i in range(8))
    edges = ((0, 0, "<", 0), (0, 1, "==", 1), (1, 0, "<=", 0), (2, 0, "!=", 0),
             (0, 1, ">=", 0), (1, 1, ">", 0), (2, 0, "*", 0))
    factor = _product(tuple(_col(i, 2) for i in range(8)))
    yield "branching", tables, edges, 1, _power(factor, 5)
