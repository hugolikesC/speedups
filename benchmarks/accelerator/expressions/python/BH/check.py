"""Independent enumeration on tiny trees and closed forms for large products."""

from itertools import product
from math import prod
from operator import eq, ge, gt, le, lt, ne
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


OPS = {"==": eq, "<": lt, "<=": le, ">": gt, ">=": ge, "!=": ne,
       "*": lambda a, b: True}
M = 1_000_000


def evaluate(expr, pick):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return pick[a][b]
    x = evaluate(a, pick)
    y = evaluate(b, pick)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def shape(expr, n):
    if type(expr) is int:
        assert abs(expr) <= M
        return 1, 1, 1
    op, a, b = expr
    if op == "col":
        assert 0 <= a < n and 0 <= b < 4
        return 1, 1, 1
    na, da, ta = shape(a, n)
    nb, db, tb = shape(b, n)
    return 1 + na + nb, 1 + max(da, db), ta * tb if op == "*" else ta + tb


def brute(tables, edges, group, expr):
    assert prod(map(len, tables)) <= 4096
    counts = {}
    totals = {}
    for rows in product(*tables):
        for child, (p, a, op, b) in enumerate(edges, 1):
            if not OPS[op](rows[p][a], rows[child][b]):
                break
        else:
            label = rows[0][group]
            counts[label] = counts.get(label, 0) + 1
            totals[label] = totals.get(label, 0) + evaluate(expr, rows)
    return tuple((k, counts[k], totals[k]) for k in sorted(counts))


def verify(tables, edges, group, expr, expected=None):
    assert len(edges) + 1 == len(tables)
    nodes, depth, terms = shape(expr, len(tables))
    assert nodes <= 95 and depth <= 32 and terms <= 64
    if expected is None:
        expected = brute(tables, edges, group, expr)
    result = solve(tables, edges, group, expr)
    assert type(result) is tuple
    for row in result:
        assert type(row) is tuple and len(row) == 3
        assert all(type(v) is int for v in row) and row[1] > 0
    assert result == expected, (result, expected, edges, expr)
    return result


def orientations():
    one = ((5, -9, 1, -17),)
    many = ((3, 1, 12, 0), (2, -1, 12, 0), (7, 4, 12, 0), (-3, 1, 12, 0))
    answers = {"==": (2, 0), "!=": (2, 9), "<": (1, 7), "<=": (3, 7),
               ">": (1, 2), ">=": (3, 2), "*": (4, 9)}
    inverse = {"<": ">", "<=": ">=", ">": "<", ">=": "<="}
    for op, pair in answers.items():
        got = verify((one, many), ((0, 2, op, 1),), 3, ("col", 1, 0))
        assert got == ((-17, *pair),)
        swapped = ((0, 1, inverse.get(op, op), 2),)
        got = verify((many, one), swapped, 2, ("col", 0, 0))
        assert got == ((12, *pair),)


def examples():
    root = ((0, 5, 0, 0), (2, 5, 1, 0), (4, 9, 2, 0), (7, -3, 3, 0))
    branch = ((5, 0, 6, 0), (1, 2, 3, 1), (7, 1, 4, 1), (3, 0, 2, 0))
    leaf = ((1, 2, -1, 4), (1, 2, -1, 4), (0, 2, 6, 0))
    tables = root, branch, leaf, leaf[:2], branch[:2], root[:2]
    edges = ((0, 0, "<", 0), (0, 2, "!=", 1), (1, 3, "==", 0),
             (3, 1, "*", 2), (4, 0, ">=", 0))
    factors = tuple(("+", ("col", i, 2), ("col", (i + 1) % 6, 3)) for i in range(6))
    expr = factors[0]
    for f in factors[1:]:
        expr = ("*", expr, f)
    assert shape(expr, 6)[2] == 64
    assert verify(tables, edges, 1, expr)
    for i in range(len(tables)):
        verify(tables[:i] + ((),) + tables[i + 1:], edges, 1, expr)

    x = ("col", 0, 2)
    verify((root,), (), 1, ("-", ("*", x, x), x))
    verify((root,), (), 1, ("-", x, x))
    verify((root,), (), 1, -M)
    term = x
    for _ in range(31):
        term = ("-", term, 5)
    verify((root,), (), 1, term)

    # Exactly 48 leaves in a single monomial at the highest field index.
    f = ("col", 7, 3)
    for _ in range(4):
        f = ("*", f, f)
    f = ("*", f, ("*", f, f))
    pair = ((0, 0, 1, M), (0, 0, 1, -M))
    verify((pair,) * 8, tuple((i, 0, "==", 0) for i in range(7)), 3, f)


def huge():
    # Every comparison holds, including the ties on inclusive boundaries.
    root = ((0, -7, 2, 0), (0, 9, -3, 0)) * 256
    middle = tuple(((k, 0, 0, 1),) * 512 for k in (0, 1, 0, -1, 1, -2))
    last = ((1, 2, M, 6), (2, 1, -M, 6)) * 256
    tables = (root, *middle, last)
    edges = ((0, 0, "==", 0), (0, 0, "<", 0), (1, 0, "<=", 0),
             (1, 0, ">", 0), (2, 0, ">=", 0), (3, 0, "!=", 0), (4, 3, "*", 2))
    count = 256 * 512**7
    assert count > 2**64
    f = ("+", ("*", ("col", 0, 2), ("-", ("col", 7, 3), ("col", 6, 0))),
         ("*", ("col", 4, 0), ("col", 5, 0)))
    verify(tables, edges, 1, f, ((-7, count, 15 * count), (9, count, -25 * count)))
    zero = ((-7, count, 0), (9, count, 0))
    verify(tables, edges, 1, ("col", 7, 2), zero)
    verify(tables, edges, 1, ("-", f, f), zero)
    verify(tables, ((0, 0, "!=", 0), *edges[1:]), 1, f, ())


def projections():
    root = ((-1, 4, 2, 1), (0, 4, 5, 2), (1, 9, 3, 2))
    # The first three fields have only 30 different combinations. The
    # fourth distinguishes every row and must be retained when referenced.
    middle = tuple((i % 5 - 2, i % 3, i % 2 - 1, i - 81) for i in range(192))
    leaf = ((5, 0, 8, 3), (6, 1, 8, -1), (7, 1, 9, 2))
    sibling = ((1, 4, -1, 2), (1, 5, 0, 1))
    tables = root, middle, leaf, sibling
    common = ("col", 1, 2)
    branch = ("+", ("col", 0, 2), ("col", 3, 1))
    for op in OPS:
        edges = ((0, 0, op, 0), (1, 1, "==", 1), (0, 3, "!=", 0))
        verify(tables, edges, 1, ("*", common, branch))
        verify(tables, edges, 1, ("*", ("+", common, ("col", 1, 3)), branch))
        verify((middle, leaf), ((0, 1, op, 1),), 0, ("col", 0, 2))

    # A misleading prefix cannot authorize merging rows with a new key.
    misleading = (middle[0],) * 128 + middle
    verify((misleading, leaf), ((0, 1, "<=", 1),), 0, ("col", 0, 3))


def seeded():
    operators = tuple(OPS)
    used = set()
    nonempty = 0
    for seed in range(560):
        rng = Random(seed)
        n = rng.randrange(1, 7)
        values = (-M, -3, -2, -1, 0, 1, 2, 5, M)
        edges = tuple((rng.randrange(i), rng.randrange(4), rng.choice(operators),
                       rng.randrange(4)) for i in range(1, n))
        used.update(e[2] for e in edges)
        data = [[[rng.choice(values) for _ in range(4)] for _ in range(rng.randrange(1, 4))]
                for _ in range(n)]
        if seed % 3:
            # Plant a witness without requiring the other rows to join.
            for table in data:
                table[0] = [rng.randrange(-5, 6) for _ in range(4)]
            for i, (p, a, op, b) in enumerate(edges, 1):
                if op != "*":
                    delta = {"<": 1, ">": -1, "!=": 2}.get(op, 0)
                    data[i][0][b] = data[p][0][a] + delta
        for table in data:
            if len(table) > 1 and rng.randrange(3) == 0:
                table[-1] = table[0][:]
            rng.shuffle(table)
        if seed % 23 == 0:
            data[rng.randrange(n)] = []
        tables = tuple(tuple(map(tuple, table)) for table in data)

        def make(leaves):
            if leaves == 1:
                if rng.randrange(5) == 0:
                    return rng.choice(values)
                return "col", rng.randrange(n), rng.randrange(4)
            split = rng.randrange(1, leaves)
            return rng.choice(("+", "-", "*", "*")), make(split), make(leaves - split)

        expr = make(rng.randrange(1, 12))
        x = ("col", rng.randrange(n), rng.randrange(4))
        if seed % 9 == 0:
            expr = ("-", x, x)
        elif seed % 9 == 1:
            expr = ("*", x, ("*", x, x))
        elif seed % 9 == 2:
            expr = rng.choice(values)
        elif seed % 9 == 3:
            expr = x
        try:
            answer = verify(tables, edges, rng.randrange(4), expr)
        except AssertionError as exc:
            raise AssertionError(f"seed {seed}") from exc
        nonempty += bool(answer)
    assert used == set(OPS) and nonempty >= 300


if __name__ == "__main__":
    orientations()
    examples()
    projections()
    huge()
    seeded()
    print("Operator, expression, large-count and 560 seeded comparisons passed")
