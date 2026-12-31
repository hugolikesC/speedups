"""Independent bounded enumeration and exact large-count checks."""

import operator
import sys
from itertools import product
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


COMPARE = {
    "==": operator.eq, "<": operator.lt, "<=": operator.le,
    ">": operator.gt, ">=": operator.ge, "!=": operator.ne,
    "*": lambda _a, _b: True,
}
ARITHMETIC = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    return ARITHMETIC[op](evaluate(a, rows), evaluate(b, rows))


def oracle(tables, edges, group, expr):
    assert prod(max(1, len(t)) for t in tables) <= 4096
    groups = {}
    for rows in product(*tables):
        if all(COMPARE[op](rows[p][a], rows[c][b])
               for c, (p, a, op, b) in enumerate(edges, 1)):
            groups.setdefault(rows[0][group], []).append(evaluate(expr, rows))
    return tuple((k, len(values), sum(values)) for k, values in sorted(groups.items()))


def check(tables, edges, group, expr, known=None):
    expected = oracle(tables, edges, group, expr) if known is None else known
    got = solve(tables, edges, group, expr)
    assert type(got) is tuple
    for record in got:
        assert type(record) is tuple and len(record) == 3
        assert all(type(v) is int for v in record)
        assert record[1] > 0
    assert got == expected, (edges, group, expr, got, expected)


def multiply(factors):
    if len(factors) == 1:
        return factors[0]
    middle = len(factors) // 2
    return "*", multiply(factors[:middle]), multiply(factors[middle:])


def repeated_keys():
    roots = ((6, 0, 2, 3), (4, 1, -1, 7), (5, 2, -3, -2))
    x, y, w = ("col", 0, 2), ("col", 0, 3), ("col", 1, 1)
    # Both terms use the same child projection. Its first and last
    # answers agree even when the middle answer or its count differs.
    expr = ("+", ("*", x, w), ("*", y, w))
    for middle in ((), ((1, 4, 0, 0),), ((1, -3, 0, 0),),
                   ((1, 4, 0, 0), (1, 0, 0, 0))):
        leaves = ((0, 4, 0, 0), (2, 4, 0, 0)) + middle
        for op in COMPARE:
            edge = ((0, 1, op, 0),)
            check((roots, leaves), edge, 0, expr)
            check((roots, leaves), edge, 1, 0)


def orientation():
    parent = ((13, -4, 2, 7),)
    child = ((11, 4, 0, 0), (5, 2, 0, 0), (3, 1, 0, 0), (7, 2, 0, 0))
    answers = {"==": (2, 12), "!=": (2, 14), "<": (1, 11), "<=": (3, 23),
               ">": (1, 3), ">=": (3, 15), "*": (4, 26)}
    for op, (count, total) in answers.items():
        edge = ((0, 2, op, 1),)
        check((parent, child), edge, 0, ("col", 1, 0), ((13, count, total),))

        # Force both choices of sorted side, repeated keys, and empty tails.
        keys = (0, -1_000_000, -1, 1, 2, 1_000_000, 1, 0)
        for outer, inner in ((keys, keys[:3]), (keys[:3], keys), (keys, keys)):
            roots = tuple((k, 7, k, 5 - i) for i, k in enumerate(outer))
            leaves = tuple((i - 3, k, 8, 9) for i, k in enumerate(inner))
            check((roots, leaves), edge, 0, ("*", ("col", 0, 3), ("col", 1, 0)))
            check((roots, leaves), edge, 1, -7)
            check((roots, ()), edge, 2, 99)


def examples():
    rows = ((2, 1, 7, -1), (-2, -1, 7, 1), (-2, -1, 7, 1), (0, 3, -8, 0))
    x, y = ("col", 0, 0), ("col", 0, 1)
    check(((),), (), 3, 2)
    check((rows,), (), 2, ("*", x, y), ((-8, 1, 0), (7, 3, 6)))
    check((rows,), (), 2, ("-", ("*", x, y), ("*", y, x)), ((-8, 1, 0), (7, 3, 0)))
    check((rows,), (), 3, multiply((x,) * 48))
    tables = (rows, rows[:2], rows[1:3], rows[:3], rows, rows[:2])
    edges = ((0, 0, "<", 1), (0, 0, "!=", 0), (1, 2, "==", 2),
             (1, 3, ">=", 3), (2, 1, "*", 1))
    terms = tuple(("+", ("col", i, 0), ("col", i, 1)) for i in range(6))
    check(tables, edges, 2, multiply(terms))
    check(tables, edges, 3, ("+", 9, ("-", multiply(terms[:3]), multiply(terms[3:]))))
    for i in range(len(tables)):
        check(tables[:i] + ((),) + tables[i + 1:], edges, 2, 11)


def seeded():
    ops = tuple(COMPARE)
    for seed in range(490):
        rng = Random(seed)
        n = rng.randint(1, 6)
        tables = []
        edges = []
        for i in range(n):
            if i:
                p = (0, i - 1, rng.randrange(i))[seed % 3]
                a, b = rng.randrange(4), rng.randrange(4)
                op = ops[(seed + i) % len(ops)]
                edges.append((p, a, op, b))
            rows = []
            for j in range(rng.randint(1, 3)):
                if j and rng.randrange(4) == 0:
                    rows.append(rows[0])
                    continue
                domain = (-3, -1, 0, 1, 2) if seed % 2 else (-1_000_000, 0, 1, 1_000_000)
                row = [rng.choice(domain) for _ in range(4)]
                if i and seed % 2 and not j and op != "*":
                    # Preserve one full witness, including strict inequalities.
                    row[b] = tables[p][0][a] + {"<": 1, ">": -1, "!=": 1}.get(op, 0)
                rows.append(tuple(row))
            tables.append(rows)
        for rows in tables:
            rng.shuffle(rows)
        if seed % 19 == 0:
            tables[rng.randrange(n)] = []

        def draw(depth):
            if not depth or rng.randrange(5) == 0:
                if rng.randrange(4) == 0:
                    return rng.randint(-8, 8)
                return "col", rng.randrange(n), rng.randrange(4)
            left = draw(depth - 1)
            right = left if rng.randrange(5) == 0 else draw(depth - 1)
            return rng.choice(("+", "-", "*", "*")), left, right

        check(tuple(map(tuple, tables)), tuple(edges), rng.randrange(4), draw(3))


def large():
    # All choices match. Each table contains 512 identical physical rows.
    n = 512
    v = 1_000_000
    root = ((17, 0, -v, 9),) * n
    bounds = (("==", 0), ("<", 1), ("<=", 0), (">", -1), (">=", 0), ("!=", 3), ("*", 8))
    tables = (root,) + tuple(((1, 4, v, bound),) * n for _, bound in bounds)
    edges = tuple((0, 1, op, 3) for op, _ in bounds)
    count = n**8
    assert count > 2**64
    cols = tuple(("col", i, 2) for i in range(8))
    check(tables, edges, 0, multiply(cols), ((17, count, -count * v**8),))
    check(tables, edges, 0, multiply(cols * 6), ((17, count, count * v**48),))
    check(tables, edges, 0, ("-", multiply(cols), multiply(cols)), ((17, count, 0),))
    check(tables, edges, 0, -3, ((17, count, -3 * count),))


if __name__ == "__main__":
    orientation()
    repeated_keys()
    examples()
    seeded()
    large()
    print("Orientation, type, 490 seeded and large exact count checks passed.")
