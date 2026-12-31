"""Independent small joins and large closed-form checks for the planner."""

import sys
from itertools import product
from math import prod
from operator import add, eq, ge, gt, le, lt, mul, ne, sub
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve

TESTS = {"==": eq, "<": lt, "<=": le, ">": gt, ">=": ge, "!=": ne}
OPS = tuple(TESTS) + ("*",)
MATH = {"+": add, "-": sub, "*": mul}


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, x, y = expr
    if op == "col":
        return rows[x][y]
    return MATH[op](evaluate(x, rows), evaluate(y, rows))


def exhaustive(tables, edges, group, expr):
    assert prod(map(len, tables)) <= 4096
    groups = {}
    for rows in product(*tables):
        for i, (p, a, op, b) in enumerate(edges, 1):
            if op != "*" and not TESTS[op](rows[p][a], rows[i][b]):
                break
        else:
            groups.setdefault(rows[0][group], []).append(evaluate(expr, rows))
    return tuple((key, len(xs), sum(xs)) for key, xs in sorted(groups.items()))


def compare(tables, edges, group, expr, expected=None):
    reference = exhaustive(tables, edges, group, expr)
    if expected is not None:
        assert reference == expected, (expected, reference)
    actual = solve(tables, edges, group, expr)
    assert type(actual) is tuple
    for row in actual:
        assert type(row) is tuple and len(row) == 3 and row[1] > 0
        assert all(type(x) is int for x in row)
    assert actual == reference, (tables, edges, group, expr, actual, reference)


def boundaries():
    # Parent key 2 compared with child keys 1, 2, 2 and 4 in shuffled order.
    root = ((91, 2, -10, -5),)
    child = ((11, 0, 4, 0), (5, 0, 2, 0), (3, 0, 1, 0), (-2, 0, 2, 0))
    by_op = {"==": (2, 3), "!=": (2, 14), "<": (1, 11), "<=": (3, 14),
             ">": (1, 3), ">=": (3, 6), "*": (4, 17)}
    for op, (count, total) in by_op.items():
        edge = ((0, 1, op, 2),)
        compare((root, child), edge, 3, ("col", 1, 0), ((-5, count, total),))
        probes = tuple((i, i, 7, -i) for i in (-1_000_000, 1, 2, 3, 4, 1_000_000))
        compare((probes, child), edge, 3, 1)
        compare((probes, child), edge, 3, ("*", ("col", 0, 0), ("col", 1, 0)))
        compare((probes, ()), edge, 3, 17, ())

    # Both siblings have a hit for the group, but never for the same row.
    crossed = (((7, 1, 2, 0), (7, 2, 1, 0)), ((1, 0, 0, 0),), ((1, 0, 0, 0),))
    compare(crossed, ((0, 1, "==", 0), (0, 2, "==", 0)), 0, 0, ())
    x, y = ("col", 0, 0), ("col", 0, 1)
    pairs = (((3, 2, 0, -1), (-3, -2, 0, -1)),)
    compare(pairs, (), 3, ("*", x, y), ((-1, 2, 12),))
    compare(pairs, (), 3, ("-", ("*", x, y), ("*", y, x)), ((-1, 2, 0),))
    compare(((),), (), 1, -9, ())


def nested():
    # The leaf can eliminate some or all middle rows before the next join.
    root = ((-1, 5, 0, 2), (0, 5, 1, -3), (2, 7, 2, 1), (3, 5, -1, 1))
    middle = ((-1, -2, 7, 0), (1, 2, 0, 0), (1, 3, 2, 0), (0, 4, 0, 0))
    leaf = ((0, -5, 1, 1), (2, 5, 1, 1), (0, 4, 0, -1))
    x, y, z = ("col", 0, 3), ("col", 1, 1), ("col", 2, 1)
    # The same local pair of factors appears with three different projections.
    expr = ("+", 17, ("*", ("*", x, x), ("+", ("*", y, z), ("-", y, z))))
    for above in OPS:
        for below in OPS:
            edges = ((0, 0, above, 0), (1, 2, below, 0))
            compare((root, middle, leaf), edges, 1, expr)
    # Only a single middle key survives, making its not-equal edge impossible.
    compare((((1, 0, 0, 0),), middle, ((2, 9, 0, 0),)),
            ((0, 0, "!=", 0), (1, 2, "==", 0)), 1, expr, ())
    # The detached subtree is empty even though its root edge is unconstrained.
    compare((root, middle, ((8, 1, 1, 0),)),
            ((0, 0, "*", 0), (1, 2, "==", 0)), 1, 5, ())
    mixed = tuple(("col", 0, j) for j in (0, 1, 0, 3, 0, 1, 3))
    compare((root,), (), 1, multiply(mixed))


def random_case(seed):
    rng = Random(seed)
    n = rng.randint(1, 6)
    pool = (-3, -1, 0, 0, 1, 2) if seed % 2 else (-10**6, 0, 4, 10**6)
    tables, edges = [], []
    for i in range(n):
        rows = [tuple(rng.choice(pool) for _ in range(4)) for _ in range(rng.randint(1, 3))]
        if i:
            p, a, b = rng.randrange(i), rng.randrange(4), rng.randrange(4)
            op = OPS[seed % len(OPS)] if i == 1 else rng.choice(OPS)
            edges.append((p, a, op, b))
            if seed % 2:  # Preserve one complete choice in half the cases.
                key = tables[p][0][a] + {"<": 1, ">": -1, "!=": 1}.get(op, 0)
                rows[0] = rows[0][:b] + (key,) + rows[0][b + 1:]
        if rng.randrange(4) == 0:
            rows.append(rows[0])
        tables.append(tuple(rows))
    if seed % 23 == 0:
        tables[rng.randrange(n)] = ()

    def column():
        return "col", rng.randrange(n), rng.randrange(4)

    def tree(depth):
        if depth == 0 or rng.randrange(6) == 0:
            return rng.choice(pool) if rng.randrange(4) == 0 else column()
        return rng.choice(("+", "-", "*", "*")), tree(depth - 1), tree(depth - 1)

    a, b, c = column(), column(), column()
    expr = rng.choice((rng.choice(pool), a, ("*", a, a),
                       ("-", ("*", a, b), ("*", b, a)),
                       ("+", ("*", a, b), ("*", a, c)), tree(3), tree(3)))
    return tuple(tables), tuple(edges), rng.randrange(4), expr


def multiply(xs):
    if len(xs) == 1:
        return xs[0]
    h = len(xs) // 2
    return "*", multiply(xs[:h]), multiply(xs[h:])


def large():
    # All seven edge operators match. No enumeration of the 2**88 choices.
    row = (3, -4, 5, -2)
    tables = ((row,) * 2048,) * 8
    edges = ((0, 0, "==", 0), (0, 1, "<", 2), (1, 3, "<=", 3),
             (1, 2, ">", 1), (2, 0, ">=", 0), (2, 3, "!=", 1), (3, 0, "*", 0))
    factors = tuple(("-", ("col", i, 0), ("col", i, 1)) for i in range(6))
    count = 2048**8
    assert solve(tables, edges, 3, multiply(factors)) == ((-2, count, count * 7**6),)
    assert solve(tables, edges, 3, -8) == ((-2, count, -8 * count),)
    assert solve(tables, edges, 3, 0) == ((-2, count, 0),)
    # Replication scales every group by the same factor, even across blocks.
    base = ((row, (4, -3, 6, 7)),) * 8
    expanded = tuple(rows * 1024 for rows in base)
    expr = multiply(tuple(("+", ("col", i, 3), i + 1) for i in (0, 1, 2, 3, 6, 7)))
    small = exhaustive(base, edges, 0, expr)
    assert len(small) == 2
    factor = 1024**8
    scaled = tuple((key, n * factor, s * factor) for key, n, s in small)
    assert solve(expanded, edges, 0, expr) == scaled

    data = (((10**6, 0, 0, 0), (-(10**6), 0, 0, 0)),)
    compare(data, (), 1, multiply((("col", 0, 0),) * 48), ((0, 2, 2 * 10**288),))


if __name__ == "__main__":
    boundaries()
    nested()
    for seed in range(560):
        compare(*random_case(seed))
    large()
    print("Passed orientation and nested joins, 560 seeded comparisons and large exact cases")
