"""Small exhaustive comparisons independent of the traversal implementation."""

import sys
from itertools import product
from math import prod
from operator import eq, ge, gt, le, lt, ne
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tiny import solve


OPS = {"<": lt, "<=": le, ">": gt, ">=": ge, "==": eq, "!=": ne,
       "*": lambda x, y: True}
M = 1_000_000


def evaluate(expr, selected):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return selected[a][b]
    x, y = evaluate(a, selected), evaluate(b, selected)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def verify(tables, edges, expr, hand=None):
    assert 1 <= len(tables) <= 8 and len(edges) + 1 == len(tables)
    assert all(len(table) <= 128 for table in tables)
    assert prod(map(len, tables)) <= 4096
    expected = 0
    for selected in product(*tables):
        if all(OPS[op](selected[p][a], selected[i][b])
               for i, (p, a, op, b) in enumerate(edges, 1)):
            expected += evaluate(expr, selected)
    if hand is not None:
        assert expected == hand
    result = solve(tables, edges, expr)
    assert type(result) is int and result == expected, (tables, edges, expr, result, expected)
    assert solve(tuple(rows[::-1] for rows in tables), edges, expr) == expected


def random_case(seed):
    rng = Random(seed)
    count = rng.randint(1, 8)
    fields = (-M, -8, -1, 0, 0, 1, 5, M)
    tables, edges = [], []
    for i in range(count):
        if i:
            p, a, b = rng.randrange(i), rng.randrange(4), rng.randrange(4)
            op = "*" if seed % 5 == 0 else rng.choice(tuple(OPS))
            edges.append((p, a, op, b))
        rows = []
        for j in range(rng.randint(1, 2 if count == 8 else 3)):
            if j and rng.randrange(4) == 0:
                rows.append(rng.choice(rows))
                continue
            if not j and seed % 2 == 0:
                # Plant a complete path, including strict bounds.
                row = [rng.randint(-6, 6) for _ in range(4)]
                if i and op != "*":
                    row[b] = tables[p][0][a] + {"<": 1, ">": -1, "!=": 1}.get(op, 0)
            else:
                row = [rng.choice(fields) for _ in range(4)]
            rows.append(tuple(row))
        tables.append(tuple(rows))
    if seed % 31 == 0:
        tables[rng.randrange(count)] = ()

    def formula(depth):
        if not depth or not rng.randrange(5):
            if not rng.randrange(4):
                return rng.choice(fields)
            return "col", rng.randrange(count), rng.randrange(4)
        left = formula(depth - 1)
        right = left if not rng.randrange(5) else formula(depth - 1)
        return rng.choice(("+", "-", "*", "*")), left, right

    return tuple(tables), tuple(edges), formula(3)


def bounds():
    p = ((9, 0, 2, 1),)
    c = ((3, 0, 0, -2), (2, 0, 0, 7), (2, 0, 0, 5), (1, 0, 0, 3))
    answers = {"<": -2, "<=": 10, ">": 3, ">=": 15, "==": 12, "!=": 1, "*": 13}
    for op, answer in answers.items():
        edges = ((0, 2, op, 0),)
        verify((p, c), edges, ("col", 1, 3), answer)
        verify((p, c[:1]), edges, -5)
        verify((p, c), edges, ("-", -3, 7))
        verify((p, c), edges, ("col", 0, 0))
        verify(((), c), edges, 1, 0)
    verify((p, c[1:3]), ((0, 2, ">", 0),), 8, 0)
    verify((c,), (), ("*", ("col", 0, 3), ("col", 0, 3)), 87)
    verify((c,), (), 3, 12)
    verify(((),), (), -1, 0)


def interleaved():
    t = ((-1, 0, 2, 1), (0, 1, -5, 2), (1, 1, 4, 8))
    tables = (t, t, t[:2], t, t[:2], t, t[:2], t[:2])
    edges = ((0, 1, "*", 2), (0, 0, "*", 1), (1, 0, "<=", 0),
             (0, 3, "*", 1), (3, 1, "!=", 0), (3, 2, "*", 0), (1, 0, ">", 0))
    a, b, c, d = ("col", 0, 2), ("col", 2, 0), ("col", 3, 2), ("col", 6, 1)
    term = ("*", ("+", a, b), ("-", c, d))
    for expr in (term, ("*", term, term), ("-", term, term), a, c, 0, -2):
        verify(tables, edges, expr)
    for i in range(8):
        verify(tables[:i] + ((),) + tables[i + 1:], edges, term, 0)

    # The largest permitted unfiltered product. Correlated signs cancel.
    data = (((1, M, 0, 0), (1, -M, 0, 0)) * 64, ((M, 0, 0, 0),) * 32)
    x, y = ("col", 0, 1), ("col", 1, 0)
    verify(data, ((0, 3, "*", 2),), ("*", x, y), 0)
    verify(data, ((0, 3, "==", 2),), ("*", ("*", x, x), ("*", y, y)), 4096 * M ** 4)

    # Only the unfiltered third table supplies values to the formula.
    tables = (data[0][:32], data[1], t)
    edges = ((0, 1, "<", 0), (1, 2, "*", 0))
    z = ("col", 2, 3)
    verify(tables, edges, ("*", z, z), 16 * 32 * (1 + 4 + 64))


def expression_limits():
    x = ("col", 0, 1)
    rows = ((0, M, 0, 0), (0, -M, 0, 0))

    def power(n):
        if n == 1:
            return x
        return "*", power(n // 2), power(n - n // 2)

    # A 95-node product, a depth-32 difference and 64 expanded terms.
    verify((rows,), (), power(48), 2 * M ** 48)
    diff = x
    for _ in range(31):
        diff = ("-", 0, diff)
    verify((rows[:1],), (), diff, -M)
    factor = ("+", x, 1)
    expr = factor
    for _ in range(5):
        expr = ("*", factor, expr)
    verify((rows,), (), expr, (M + 1) ** 6 + (1 - M) ** 6)


def main():
    bounds()
    interleaved()
    expression_limits()
    seen = set()
    for seed in range(800):
        tables, edges, expr = random_case(seed)
        seen.update(edge[2] for edge in edges)
        verify(tables, edges, expr)
    assert seen == set(OPS)
    print("Passed 800 random trees, all operators and explicit boundary checks.")


if __name__ == "__main__":
    main()
