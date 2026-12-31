"""Independent enumeration for the bounded scalar query contract."""

from itertools import product
from math import prod
from operator import eq, ge, gt, le, lt, ne
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tiny import solve


REL = {"==": eq, "!=": ne, "<": lt, "<=": le, ">": gt, ">=": ge, "*": lambda x, y: True}


def arithmetic(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    left = arithmetic(a, rows)
    right = arithmetic(b, rows)
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    assert op == "*"
    return left * right


def shape(expr, n):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    op, a, b = expr
    if op == "col":
        assert 0 <= a < n and 0 <= b < 4
        return 1, 1, 1
    x, h, u = shape(a, n)
    y, d, v = shape(b, n)
    return x + y + 1, 1 + max(h, d), u * v if op == "*" else u + v


def verify(tables, edges, expr, known=None):
    assert len(edges) + 1 == len(tables) <= 8
    assert max(map(len, tables)) <= 128
    assert prod(max(1, len(table)) for table in tables) <= 4096
    nodes, depth, terms = shape(expr, len(tables))
    assert nodes <= 95 and depth <= 32 and terms <= 64
    expected = 0
    for rows in product(*tables):
        for i, (p, a, op, b) in enumerate(edges, 1):
            if not REL[op](rows[p][a], rows[i][b]):
                break
        else:
            expected += arithmetic(expr, rows)
    if known is not None:
        assert expected == known, (edges, expr, known, expected)
    actual = solve(tables, edges, expr)
    assert type(actual) is int and actual == expected, (tables, edges, expr, expected, actual)


def pair_checks():
    x, y = ("col", 0, 0), ("col", 1, 3)
    left = tuple((i - 4, v, 0, i) for i, v in enumerate((-5, 2, 1, 2, 0, 3, -2, 3)))
    right = tuple((0, 0, v, 2 * i - 3) for i, v in enumerate((2, -2, 2, 1, 3, 0, -5)))
    local = ("-", ("*", x, x), 3)
    other = ("+", y, ("col", 1, 2))
    formulas = (7, -3, x, y, local, other, ("*", x, y), ("-", y, x), ("+", x, y),
                ("*", other, local), ("-", local, other), ("+", other, local),
                ("*", 3, ("-", x, y)), ("-", ("*", y, x), 4),
                ("*", ("+", x, y), ("-", y, x)))
    for op in REL:
        edges = ((0, 1, op, 2),)
        for n, m in ((1, 1), (8, 1), (1, 7), (2, 3), (8, 4), (8, 5), (8, 7)):
            for expr in formulas:
                verify((left[:n], right[:m]), edges, expr)
    # The child keys tie twice with the only parent. Test operand direction.
    a = ((0, 2, 0, 0),)
    b = ((0, 0, 1, 1), (0, 0, 2, 2), (0, 0, 2, 4), (0, 0, 3, 8))
    for op, answer in (("==", 6), ("!=", 9), ("<", 8), ("<=", 14),
                       (">", 1), (">=", 7), ("*", 15)):
        verify((a, b), ((0, 1, op, 2),), y, answer)


def fixed_sources():
    # The variable sources are numbered 1 and 3. Both are also constrained by
    # fixed relatives. A late filter can shrink the second to one row or none.
    left = tuple((i, i - 4, 11, -i) for i in range(10))
    right = tuple((i, 5, i % 5 - 2, i - 4) for i in range(9))
    x = ("+", ("col", 1, 3), ("col", 0, 1))
    y = ("-", ("col", 4, 1), ("col", 3, 3))
    fixed = ("col", 2, 1)
    mixed = ("-", x, y)
    for op in REL:
        for lo, hi, stop in ((1, 2, 7), (0, -4, 3), (1, 2, 0), (1, 2, -1)):
            tables = (((4, -9, hi, 0),), left, ((0, 7, lo, 2),), right, ((stop, 2, 4, -1),))
            edges = ((0, 2, ">=", 1), (1, 0, ">=", 2), (1, 1, op, 2), (3, 0, "<=", 0))
            for expr in (2, x, y, fixed, mixed, ("-", y, x), ("*", y, x),
                         ("*", mixed, fixed), ("+", mixed, y), ("-", fixed, mixed)):
                verify(tables, edges, expr)
            verify(tables[:3], edges[:2], ("-", x, fixed))
    # Two independent varying sources, attached to the same fixed parent.
    tables = (((9, -1, 2, -1),), left, ((0, 0, 0, 3),), right, ((8, -5, 0, 1),))
    edges = ((0, 0, ">=", 0), (1, 0, "*", 2), (0, 2, ">=", 2), (3, 0, "<=", 0))
    verify(tables, edges, ("*", mixed, mixed))
    verify(tables, edges, ("-", y, x))


def boundaries():
    x = ("col", 0, 3)
    m = 1_000_000
    pair = ((0, 1, 2, m), (0, -1, 2, -m))
    verify(((),), (), -2, 0)
    verify((pair,), (), x, 0)
    verify((pair,), (), -3, -6)
    high = x
    for _ in range(4):
        high = ("*", high, high)
    verify((pair,), (), ("*", high, ("*", high, high)), 2 * 10**288)
    deep = x
    for _ in range(31):
        deep = ("*", -1, deep)
    verify((pair[:1],), (), deep, -m)
    a = tuple((i, i % 7, -i, i - 53) for i in range(128))
    b = tuple((i, 1, i % 5, 3 - i) for i in range(32))
    y = ("col", 1, 3)
    for op in ("*", "<=", "!="):
        verify((a, b), ((0, 1, op, 2),), ("*", x, y))
        verify((a, b), ((0, 1, op, 2),), ("*", ("+", x, y), ("-", x, y)))
    tables = (a[:4],) * 4 + (b[:2],) * 4
    cross = ((0, 0, "*", 1),) * 7
    verify(tables, cross, -17, -17 * 4096)
    verify(tables, cross, ("col", 6, 2), 2048)
    verify(tables, cross, ("-", ("col", 7, 3), x))
    expr = 1
    for i in range(6):
        expr = ("*", expr, ("+", ("col", i, 0), ("col", i + 1, 3)))
    edges = ((0, 1, ">=", 1), (0, 2, "==", 2), (2, 0, "!=", 0),
             (2, 3, "<", 3), (1, 2, "<=", 2), (4, 3, "*", 3), (4, 3, ">", 3))
    verify(tables, edges, expr)
    verify(tables, edges, 1)
    verify(tables, edges, ("-", x, ("col", 7, 0)))
    for index in range(len(tables)):
        verify(tables[:index] + ((),) + tables[index + 1:], edges, 1, 0)


def independent(seed):
    rng = Random(seed)
    n = rng.choice((1, 2, 2, 2, 3, 3, 4, 5, 6, 7, 8))
    choices = (-1_000_000, -5, -2, -1, 0, 0, 1, 2, 4, 1_000_000)
    anchored = seed % 3 != 0
    rows_left = 512
    tables = []
    edges = []
    for i in range(n):
        limit = 32 if n == 1 else 12 if n == 2 else 3
        size = rng.randint(1, min(limit, rows_left))
        rows_left //= size
        rows = []
        for j in range(size):
            if j and rng.randrange(4) == 0:
                rows.append(rng.choice(rows))
            elif not j and anchored:
                rows.append(tuple(rng.randint(-3, 3) for _ in range(4)))
            else:
                rows.append(tuple(rng.choice(choices) for _ in range(4)))
        if i:
            p, a, b = rng.randrange(i), rng.randrange(4), rng.randrange(4)
            op = rng.choice(tuple(REL))
            edges.append((p, a, op, b))
            if anchored and op != "*":
                v = tables[p][0][a] + {"<": 1, "!=": 1, ">": -1}.get(op, 0)
                rows[0] = rows[0][:b] + (v,) + rows[0][b + 1:]
        tables.append(tuple(rows))
    if seed % 31 == 0:
        tables[rng.randrange(n)] = ()

    def column():
        return ("col", rng.randrange(n), rng.randrange(4))

    def make(leaves):
        if leaves == 1:
            return rng.choice(choices) if rng.randrange(4) == 0 else column()
        split = rng.randrange(1, leaves)
        return (rng.choice(("+", "-", "*", "*")), make(split), make(leaves - split))

    x = column()
    if seed % 10 == 0:
        expr = rng.choice(choices)
    elif seed % 10 == 1:
        expr = x
    elif seed % 10 == 2:
        expr = ("*", x, ("*", x, column()))
    elif seed % 10 == 3:
        term = make(5)
        expr = ("-", term, term)
    elif seed % 10 == 4:
        expr = ("*", ("-", 2, 2), column())
    else:
        expr = make(rng.randint(2, 11))
    return tuple(tables), tuple(edges), expr


if __name__ == "__main__":
    pair_checks()
    fixed_sources()
    boundaries()
    for seed in range(1400):
        verify(*independent(seed))
    print("All pair, boundary and 1400 independently seeded checks passed.")
