"""Four polynomial identities presented as eight independent input cases."""


def _col(table, field):
    return ("col", table, field)


def _mul(first, *rest):
    for term in rest:
        first = ("*", first, term)
    return first


def _parts(i):
    return _mul(_col(i, 0), _col(i, 1)), _mul(_col(i, 2), _col(i, 3))


def _fourth(x):
    return _mul(x, x, x, x)


def _distributed_pair(i, j):
    x, y = _parts(i)
    u, v = _parts(j)
    positive = ("+", _mul(v, y), _mul(x, u))
    negative = ("+", _mul(u, y), _mul(v, x))
    return ("-", positive, negative)


def cases():
    # The x column sums to zero, yet its within-row products do not.
    tables = (
        ((2, -1, 7, -11), (-3, 4, -1, 0), (1, 3, 5, 8)),
        ((1, 2, 3, 5), (4, 5, 6, -2), (4, 5, 6, -2)),
        ((9, 8, 7, 6), (5, 4, 3, 2)),
    )
    x, y, z = _col(0, 0), _col(0, 1), _col(1, 3)
    yield "crossed", tables, _mul(("+", x, _mul(2, y)), ("-", z, x))
    positive = ("+", _mul(z, y, 2), _mul(x, z))
    negative = ("+", _mul(y, 2, x), _mul(x, x))
    yield "expanded", tables, ("-", positive, negative)

    # Change both table numbering and field numbering in the second form.
    first = ((1, 8, 2, -9), (3, -1, -1, 5))
    second = ((-1, 2, 17, 1), (3, 0, -3, 4), (6, -3, 4, 2))
    scale = ((0, 0, 2, 0), (0, 0, -5, 0))
    a, c = _col(0, 0), _col(0, 2)
    b, d, e = _col(1, 1), _col(1, 3), _col(2, 2)
    difference = ("-", _mul(a, b), _mul(c, d))
    addition = ("+", _mul(b, a), _mul(d, c))
    yield "factored", (first, second, scale), _mul(e, difference, addition)
    moved = (scale, tuple(r[2:] + r[:2] for r in first), tuple(r[::-1] for r in second))
    a, c = _col(1, 2), _col(1, 0)
    b, d, e = _col(2, 2), _col(2, 0), _col(0, 2)
    yield "renumbered", moved, ("-", _mul(b, e, a, b, a), _mul(c, d, d, e, c))

    # The large fourth powers and every mixed product cancel pointwise.
    tables = (
        tuple((1000000 - 13 * i, i, 0, -1) for i in range(16)),
        tuple((1, -1000000 + 23 * i, i, 0) for i in range(16)),
        tuple((i, -1, 997000 - 17 * i, 0) for i in range(16)),
    )
    p, q, r = (_fourth(_col(i, i)) for i in range(3))
    left = _mul(("-", p, ("-", q, r)), ("+", q, r))
    right = ("+", ("+", _mul(q, p), _mul(r, p)), ("-", _mul(r, r), _mul(q, q)))
    yield "residual", tables, ("+", 7, ("-", left, right))
    yield "constant", tables, 7

    # Both forms have 256 terms before collection. The second uses 127 nodes.
    tables = tuple(((i + 1, 2, 1, 1), (-i - 1, 1, 1, -1)) for i in range(8))
    yield "eightfold", tables, _mul(*(("-", *_parts(i)) for i in range(8)))
    pairs = ((7, 0), (3, 4), (1, 6), (5, 2))
    yield "regrouped", tables, _mul(*(_distributed_pair(i, j) for i, j in pairs))
