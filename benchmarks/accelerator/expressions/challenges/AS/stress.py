"""Small exact examples that require row-local products."""


def _col(table, field):
    return ("col", table, field)


def _product(*factors):
    if len(factors) == 1:
        return factors[0]
    mid = len(factors) // 2
    return ("*", _product(*factors[:mid]), _product(*factors[mid:]))


def cases():
    # All groups have the same distribution for each individual factor.
    pairs = tuple(
        (5 * y, 0, group, 3 * x)
        for x in (-1, 1)
        for group, signs in ((8, (-x, -x)), (-8, (x, x)), (0, (-1, 1)))
        for y in signs
    )
    yield ("paired", (pairs,), (), 2, _product(_col(0, 0), _col(0, 3)))

    # The sign of the triple product is invisible in every pairwise view.
    roots = ((0, 0, 0, 1), (0, 0, 0, -1), (0, 0, 0, 1), (0, 0, 0, 2))
    triples = tuple((g, x, y, g * x * y)
                    for g in (1, -1) for x in (-1, 1) for y in (1, -1))
    yield ("parity", (roots, triples), ((0, 3, "==", 0),), 3,
           _product(_col(1, 1), _col(1, 2), _col(1, 3)))

    roots = ((0, 5, 1, 0), (0, 5, -1, -2), (0, -1, 2, 1),
             (0, 7, -2, 5), (0, 0, -1, -2))
    samples = ((1, 3, 2, 0), (-1, -2, 3, 0), (1, -3, -1, 0), (2, 4, 0, 0))
    residual = ("-", _col(1, 1), _col(0, 3))
    yield ("square", (roots, samples), ((0, 2, ">=", 0),), 1,
           _product(_col(1, 2), residual, residual))

    # Four entries of a matrix travel together. Expansion has 64 terms.
    m = 1_000_000
    roots = ((-2, 11, 0, 0), (1, 11, 0, 0), (3, -2, 0, 0))
    matrices = ((m, m - 1, m - 1, m - 2), (m - 1, m, m - 2, m - 1),
                (m, m, m - 3, m - 3), (1, 1, 1, 3))
    determinant = ("-", _product(_col(1, 0), _col(1, 3)),
                   _product(_col(1, 1), _col(1, 2)))
    yield ("minor", (roots, matrices), ((0, 2, "*", 3),), 1,
           _product(_col(0, 0), *([determinant] * 6)))

    # Use all 48 leaves and place a unit between two cancelling powers.
    roots = ((2, 0, 0, 22), (3, 0, 0, 33), (1, 0, 0, 11))
    powers = ((m, 1, 0, m), (-m, 1, 0, -m), (0, 1, 0, m),
              (m, 2, 0, m), (1, 2, 0, -1), (-m, 2, 0, m))
    # Start with a depth-six product and extend just one side to depth 32.
    power = _product(*([_col(1, 0)] * 21), _col(1, 3))
    for _ in range(26):
        power = ("*", _col(1, 0), power)
    yield ("exponent", (roots, powers), ((0, 0, "!=", 1),), 3, power)

    # The two rows in group -5 have matches on opposite branches only.
    roots = ((0, 2, 9, 1), (1, 3, 9, -4), (2, 1, 4, 0),
             (3, 3, -5, 1), (0, 0, -5, 1))
    left = ((1, -1, 1, 0), (2, 2, 3, 0), (2, -2, 1, 0), (3, 1, 2, 0))
    right = ((1, 1, 0, 0), (2, 2, 1, 0), (1, -2, 1, 0), (-1, 1, 2, 0))
    base = ("+", _product(_col(0, 0), _col(0, 1)), _col(0, 3))
    yield ("fork", (roots, left, right), ((0, 0, "<", 0), (0, 1, ">", 2)), 2,
           _product(base, _col(1, 1), _col(1, 2), _col(2, 0), _col(2, 1)))

    # Two different moments of the same child enter with different weights.
    roots = ((1, 5, 1, 1), (2, -7, -1, -2), (3, 9, 5, 4), (4, 10, 1, 1))
    middle = ((1, 2, 3, 10), (1, 2, -3, 20), (3, -1, 4, 10), (4, 99, 99, 30))
    leaves = ((1, 10, 2, 0), (-1, 10, -2, 0), (1, 20, -2, 0), (-1, 20, 2, 0))
    x, y = _col(1, 1), _col(1, 2)
    u, v = _col(2, 0), _col(2, 2)
    first = _product(_col(0, 2), x, y, u, v)
    second = _product(-2, _col(0, 3), ("-", x, y), u, u)
    yield ("bridge", (roots, middle, leaves), ((0, 0, "<=", 0), (1, 3, "==", 1)),
           1, ("+", first, second))

    # All twelve individual factors sum to zero. Each paired sum is nonzero.
    tables, factors = [], []
    for i, a in enumerate((1, -2, 3, -4, 5, -6)):
        rows = ((-2, -a, 0, 8), (-1, a, 0, -8), (1, -a, 0, -8), (2, a, 0, 8))
        offset = i % 4
        tables.append(tuple(r[offset:] + r[:offset] for r in rows))
        factors.extend((_col(i, -offset % 4), _col(i, (1 - offset) % 4)))
    edges = tuple((p, 0, "*", 1) for p in (0, 0, 1, 2, 2))
    yield ("tensor", tuple(tables), edges, 3, _product(*factors))
