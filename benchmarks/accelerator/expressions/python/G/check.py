"""Independent checks by literal row selection and expression evaluation."""

import sys
from itertools import product
from math import prod
from operator import eq, ge, gt, le, lt, ne
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


OPS = {"==": eq, "<": lt, "<=": le, ">": gt, ">=": ge, "!=": ne,
       "*": lambda x, y: True}
LIMIT = 1_000_000


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, x, y = expr
    if op == "col":
        return rows[x][y]
    a, b = evaluate(x, rows), evaluate(y, rows)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    assert op == "*"
    return a * b


def oracle(tables, edges, group, expr):
    assert prod(max(1, len(t)) for t in tables) <= 4096
    counts, totals = {}, {}
    for choice in product(*tables):
        for child, (p, a, op, b) in enumerate(edges, 1):
            if not OPS[op](choice[p][a], choice[child][b]):
                break
        else:
            key = choice[0][group]
            counts[key] = counts.get(key, 0) + 1
            totals[key] = totals.get(key, 0) + evaluate(expr, choice)
    return tuple((k, counts[k], totals[k]) for k in sorted(counts))


def verify(args, expected=None):
    if expected is None:
        expected = oracle(*args)
    result = solve(*args)
    assert type(result) is tuple
    for row in result:
        assert type(row) is tuple and len(row) == 3
        assert all(type(x) is int for x in row)
        assert row[1] > 0
    assert result == expected, (args, result, expected)


def orientations():
    # Parent value 2 faces one smaller, two equal and one larger child.
    root = ((0, -44, 0, 2),)
    other = ((3, 0, 7, 0), (2, 0, 5, 0), (1, 0, 3, 0), (2, 0, -1, 0))
    cases = {"==": (2, 4), "<": (1, 7), "<=": (3, 11), ">": (1, 3),
             ">=": (3, 7), "!=": (2, 10), "*": (4, 14)}
    for op, (count, total) in cases.items():
        args = ((root, other), ((0, 3, op, 0),), 1, ("col", 1, 2))
        verify(args, ((-44, count, total),))
        values = (-LIMIT, -1, 2, 3, LIMIT)
        parents = tuple((v, 1, v, -v) for v in reversed(values))
        verify(((parents, other), ((0, 0, op, 0),), 2,
                ("*", ("col", 0, 3), ("col", 1, 2))))

    # Every pair of edge orientations, both on a chain and at a fork.
    leaves = ((8, 2, 3, 1), (-7, -2, 6, 2), (9, 2, 4, 2))
    a, b, c = ("col", 0, 0), ("col", 1, 2), ("col", 2, 0)
    expr = ("*", ("-", a, b), ("+", b, c))
    for first, second in product(OPS, repeat=2):
        for parent in (0, 1):
            edges = ((0, 0, first, 0), (parent, 0, second, 1))
            verify(((parents, other, leaves), edges, 1, expr))


def disconnected():
    tables = (
        ((-7, 2, 0, 0), (-7, -1, 0, 0), (3, -5, 0, 0)),
        ((-2, 4, 1, 0), (2, 4, 1, 0)),
        ((4, 3, 0, 0), (4, 5, 0, 0), (5, 7, 0, 0)),
        ((0, 9, 0, 0), (1, 7, 0, 0)),
        ((1, 0, 0, 0), (2, 0, 0, 0)),
    )
    edges = ((0, 0, "*", 1), (1, 1, "==", 0), (1, 2, "*", 0), (3, 0, "<", 0))
    x, a, b, c = ("col", 0, 1), ("col", 1, 0), ("col", 2, 1), ("col", 3, 1)
    expr = ("-", ("+", ("*", a, c), x), ("*", a, b))
    # The components have four and three choices. Both terms containing a cancel.
    verify((tables, edges, 0, expr), ((-7, 24, 12), (3, 12, -60)))
    verify((tables, edges, 0, ("*", expr, expr)))
    impossible = tables[:2] + (((5, 3, 0, 0),),) + tables[3:]
    verify((impossible, edges, 0, 8), ())


def tiny(seed):
    rng = Random(seed)
    n = rng.randint(1, 8)
    tables, edges = [], []
    pool = (-LIMIT, -4, -1, 0, 0, 1, 3, LIMIT)
    for i in range(n):
        if i:
            p, a, b = rng.randrange(i), rng.randrange(4), rng.randrange(4)
            op = rng.choice(tuple(OPS))
            edges.append((p, a, op, b))
        rows = []
        for j in range(rng.randint(1, 3 if n < 7 else 2)):
            if j and rng.randrange(4) == 0:
                rows.append(rows[0])
                continue
            if not j and seed % 2 == 0:
                # Plant a whole matching choice in half of the batches.
                row = [rng.randint(-5, 5) for _ in range(4)]
                if i and op != "*":
                    row[b] = tables[p][0][a] + {"<": 1, ">": -1, "!=": 1}.get(op, 0)
            else:
                row = [rng.choice(pool) for _ in range(4)]
            rows.append(tuple(row))
        tables.append(tuple(rows))
    if seed % 29 == 0:
        tables[rng.randrange(n)] = ()

    def formula(height):
        if not height or rng.randrange(6) == 0:
            if rng.randrange(4) == 0:
                return rng.choice(pool)
            return "col", rng.randrange(n), rng.randrange(4)
        x = formula(height - 1)
        y = x if not rng.randrange(5) else formula(height - 1)
        return rng.choice(("+", "-", "*", "*")), x, y

    return tuple(tables), tuple(edges), rng.randrange(4), formula(3)


def algebra():
    tables = tuple(((0, i, i + 2, 1 - i), (1, i, -i - 3, i + 5)) for i in range(8))
    edges = ((0, 0, "<=", 0), (0, 0, "==", 0), (1, 0, ">", 0),
             (1, 0, "!=", 0), (0, 1, "*", 2), (5, 0, ">=", 0), (4, 0, "<", 0))
    factors = tuple(("+" if i % 2 else "-", ("col", i, 2), ("col", i + 1, 3))
                    for i in range(6))
    expr = factors[0]
    for factor in factors[1:]:
        expr = ("*", expr, factor)
    verify((tables, edges, 0, expr))  # 64 terms before combining.

    x, y = ("col", 1, 2), ("col", 7, 3)
    canceled = ("-", ("*", x, y), ("*", y, x))
    for expression in (0, -8, x, canceled, ("+", canceled, 5), ("*", x, x)):
        verify((tables, edges, 0, expression))
    verify((tables, edges, 0, ("*", ("+", x, y), ("-", x, y))))
    for i in range(8):
        verify((tables[:i] + ((),) + tables[i + 1:], edges, 2, expr), ())

    # Use all 95 nodes for a balanced product of 48 copies of one field.
    def power(n):
        if n == 1:
            return "col", 0, 1
        return "*", power(n // 2), power(n - n // 2)

    t = ((1, LIMIT, 0, 0), (1, -LIMIT, 0, 0), (-1, 0, 0, 0))
    verify(((t,), (), 0, power(48)), ((-1, 1, 0), (1, 2, 2 * LIMIT ** 48)))


def fanout():
    rows = tuple((i, -i, 3, -LIMIT if i % 2 else LIMIT) for i in range(8))
    tables = tuple((row,) * 512 for row in rows)
    edges = ((0, 2, "==", 2), (0, 0, "<", 0), (1, 2, "<=", 2),
             (2, 1, ">", 1), (2, 2, ">=", 2), (3, 0, "!=", 0), (4, 3, "*", 0))
    expr = ("+", ("*", ("col", 0, 3), ("col", 7, 3)),
            ("*", ("col", 6, 3), ("col", 1, 3)))
    count = 1 << 72
    for formula, per_choice in ((expr, -2 * LIMIT ** 2), (-3, -3), (0, 0)):
        verify((tables, edges, 2, formula), ((3, count, count * per_choice),))


def main():
    orientations()
    disconnected()
    algebra()
    for seed in range(800):
        verify(tiny(seed))
    fanout()
    print("Passed 800 seeded comparisons, orientation, algebra and 2**72-count checks.")


if __name__ == "__main__":
    main()
