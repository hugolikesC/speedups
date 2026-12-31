"""Differential and analytic checks for the scalar contraction engine."""

from itertools import product
from math import prod
import operator
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


REL = {
    "==": operator.eq, "!=": operator.ne, "<": operator.lt, "<=": operator.le,
    ">": operator.gt, ">=": operator.ge, "*": lambda a, b: True,
}
ARITH = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def value(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    return ARITH[op](value(a, rows), value(b, rows))


def size(expr, n, depth=1):
    assert depth <= 32
    if type(expr) is int:
        assert abs(expr) <= 1000000
        return 1, 1
    op, a, b = expr
    if op == "col":
        assert 0 <= a < n and 0 <= b < 4
        return 1, 1
    l, x = size(a, n, depth + 1)
    r, y = size(b, n, depth + 1)
    return l + r + 1, x * y if op == "*" else x + y


def compare(tables, edges, expr):
    assert 1 <= len(tables) == len(edges) + 1 <= 8
    assert prod(map(len, tables)) <= 2048
    nodes, terms = size(expr, len(tables))
    assert nodes <= 95 and terms <= 64
    expected = 0
    for rows in product(*tables):
        if all(REL[op](rows[p][a], rows[i][b])
               for i, (p, a, op, b) in enumerate(edges, 1)):
            expected += value(expr, rows)
    result = solve(tables, edges, expr)
    assert type(result) is int and result == expected, (tables, edges, expr, result, expected)


def randomized():
    rng = Random(271309)
    fields = (-1000000, -3, -1, 0, 0, 0, 1, 2, 3, 1000000)
    operations = tuple(REL)

    def tree(n, depth):
        if not depth or rng.randrange(5) == 0:
            if rng.randrange(5) == 0:
                return rng.choice(fields)
            return "col", rng.randrange(n), rng.randrange(4)
        x = tree(n, depth - 1)
        y = x if rng.randrange(4) == 0 else tree(n, depth - 1)
        return rng.choice(("+", "-", "*", "*")), x, y

    for t in range(840):
        n = rng.randrange(1, 9)
        tables = []
        for i in range(n):
            rows = []
            for _ in range(rng.randint(1, 3 if n < 7 else 2)):
                if rows and rng.randrange(4) == 0:
                    rows.append(rows[0])
                else:
                    rows.append(tuple(rng.choice(fields) for _ in range(4)))
            tables.append(tuple(rows))
        if t % 19 == 0:
            tables[rng.randrange(n)] = ()
        edges = []
        for i in range(1, n):
            parent = (0, i - 1, rng.randrange(i))[t % 3]
            op = "*" if t % 13 == 0 else rng.choice(operations)
            edges.append((parent, rng.randrange(4), op, rng.randrange(4)))
        x = ("col", 0, rng.randrange(4))
        y = ("col", n - 1, rng.randrange(4))
        arbitrary = tree(n, 3)
        expr = (
            arbitrary, ("*", x, y), rng.choice(fields), ("-", x, y),
            ("+", ("*", x, x), ("*", y, y)), ("*", arbitrary, ("-", x, y)),
            ("-", ("+", arbitrary, y), arbitrary), ("+", arbitrary, ("*", x, y)),
            ("*", ("+", x, y), ("-", y, x)), ("-", ("*", x, y), ("*", y, x)),
        )[t % 10]
        compare(tuple(tables), tuple(edges), expr)


def boundaries():
    a = ((-2, 4, 7, -2), (0, 3, -1, 0), (1, 9, 1, 2), (1, 9, 1, 2))
    b = ((1, 1, 3, 5), (1, -1, 3, -5), (-2, 4, -3, 6), (3, 0, 0, -7))
    c = ((0, -1, 1, 1), (0, 2, 2, 1), (1, -1, 2, -1))
    x, y, z = ("col", 0, 1), ("col", 1, 3), ("col", 2, 2)
    expr = ("+", ("*", x, y), ("+", x, ("*", y, y)))
    for op in REL:
        for tables in ((a, b), (b, a)):
            for f in (1, x, y, ("*", x, y), ("-", x, y), expr):
                compare(tables, ((0, 0, op, 0),), f)
        for other in REL:
            edges = ((0, 0, op, 0), (1, 1, other, 1))
            compare((a, b, c), edges, ("+", expr, ("*", z, ("-", x, 2))))
            compare((a, b, c), edges, ("*", ("+", y, z), ("-", y, z)))
            compare((a, b, c), edges, ("-", x, 5))
            compare((a, b, c), edges, -4)

    # Opposite signed values cancel for one key, while other terms still
    # require both physical rows under that key.
    compare((a, b[:2]), ((0, 0, "==", 0),), ("+", ("*", x, y), x))
    compare((a, b, c), ((0, 0, "!=", 0), (0, 1, "==", 1)), expr)
    compare((a, b, ()), ((0, 0, "==", 0), (0, 0, "*", 0)), 1)

    # Seven siblings, 64 distributed terms, and several shared projections.
    branch = ((1, 1, 3, 5), (1, -1, 3, 2))
    tables = (a[:2],) + (branch,) * 7
    formula = x
    for j in range(1, 7):
        formula = ("*", formula, ("+", ("col", j, 1), ("col", j, 3)))
    formula = ("*", formula, ("col", 7, 2))
    edges = tuple((0, j % 4, "!=", 1) for j in range(1, 8))
    compare(tables, edges, formula)
    compare(tables, tuple((j - 1, 0, "<=", 0) for j in range(1, 8)), formula)

    # The same child polynomial appears in different orders, scaled by +6
    # and -9. An independent term also needs the matching row count.
    u = ("col", 1, 2)
    v = ("col", 0, 3)
    lhs = ("*", ("*", 6, x), ("+", u, ("*", 2, y)))
    rhs = ("*", ("*", -9, v), ("+", ("*", 2, y), u))
    for op in REL:
        edge = ((0, 0, op, 0),)
        compare((a, b), edge, ("+", lhs, rhs))
        compare((a, b), edge, ("+", ("+", lhs, rhs), x))
        compare((a, b[:1]), edge, ("+", lhs, rhs))
        compare((a[:1], b), edge, ("+", lhs, rhs))

    # Unequal cuts can have equal signed sums. An unrelated channel
    # must retain its original weights when one projection collapses.
    equal_sums = ((-1, 1, 7, 2), (0, 2, -4, -2), (1, 3, -2, 0))
    compare((a, equal_sums), ((0, 0, ">=", 0),),
            ("+", ("*", x, y), ("*", v, u)))

    # Maximum depth and maximum number of nodes in separate formulas.
    power = x
    for _ in range(31):
        power = ("*", power, x)
    compare((a,), (), power)
    leaves = [("col", j % 3, (j // 3) % 4) for j in range(48)]
    while len(leaves) > 1:
        pairs = [("*", leaves[k], leaves[k + 1]) for k in range(0, len(leaves) - 1, 2)]
        if len(leaves) % 2:
            pairs.append(leaves[-1])
        leaves = pairs
    compare((a, b, c), ((0, 1, ">", 0), (0, 0, "!=", 1)), leaves[0])


def analytic():
    # Each of eight independent tables has 2**14 physical choices. The
    # mean within-row product in table zero is (2*7 + (-4)*3)/2 = 1.
    n = 16384
    pairs = ((2, 7, 0, 10), (-4, 3, 0, 10)) * (n // 2)
    fixed = ((-5, 0, 0, 10),) * n
    tables = (pairs,) + (fixed,) * 7
    expr = ("*", ("*", ("col", 0, 0), ("col", 0, 1)), ("col", 7, 0))
    for op in ("*", "=="):
        result = solve(tables, ((0, 3, op, 3),) * 7, expr)
        assert type(result) is int and result == -5 * n**8
    assert solve(tables, ((0, 3, ">", 3),) * 7, expr) == 0

    # With half the child keys at each of two extremes, each root key
    # admits half the children. All seven selector slots carry a vector.
    branches = ((0, 7, 8, 9), (1, -3, 4, 5)) * (n // 2)
    roots = ((0, 3, 0, 1), (1, -2, 1, 0)) * (n // 2)
    mixed = (roots,) + (branches,) * 7
    additive = ("col", 0, 1)
    for i in range(1, 8):
        additive = ("+", additive, ("col", i, 1))
    result = solve(mixed, ((0, 0, "==", 0),) * 7, additive)
    assert type(result) is int and result == ((3 + 7 * 7) + (-2 - 7 * 3)) * (n // 2)**8


if __name__ == "__main__":
    randomized()
    boundaries()
    analytic()
    print("840 random trees, relation and expression boundaries, and analytic checks passed.")
