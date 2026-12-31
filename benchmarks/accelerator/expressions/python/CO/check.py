"""Independent checks for exact grouped sums over physical row combinations."""

from itertools import product
from math import prod
from operator import add, eq, ge, gt, le, lt, mul, ne, sub
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


OPS = {"==": eq, "!=": ne, "<": lt, "<=": le, ">": gt, ">=": ge, "*": lambda x, y: True}
ARITHMETIC = {"+": add, "-": sub, "*": mul}


def col(i, k):
    return "col", i, k


def direct(expr, rows):
    if type(expr) is int:
        return expr
    op, left, right = expr
    if op == "col":
        return rows[left][right]
    return ARITHMETIC[op](direct(left, rows), direct(right, rows))


def exhaustive(tables, edges, group, expr):
    assert prod(map(len, tables)) <= 4096
    groups = {}
    for rows in product(*tables):
        for i, (p, a, op, b) in enumerate(edges, 1):
            if not OPS[op](rows[p][a], rows[i][b]):
                break
        else:
            label = rows[0][group]
            count, total = groups.get(label, (0, 0))
            groups[label] = count + 1, total + direct(expr, rows)
    return tuple((label, *groups[label]) for label in sorted(groups))


def check(tables, edges, group, expr, known=None):
    expected = exhaustive(tables, edges, group, expr) if known is None else known
    result = solve(tables, edges, group, expr)
    assert type(result) is tuple
    for row in result:
        assert type(row) is tuple and len(row) == 3
        assert all(type(x) is int for x in row) and row[1] > 0
    assert result == expected, (tables, edges, group, expr, result, expected)


def hand_checks():
    root = ((9, 0, 4, -4),)
    child = tuple((8, 2, k, 7) for k in (-2, 0, 0, 3))
    expected = {
        "==": (2, 0), "!=": (2, 1), "<": (1, 3), "<=": (3, 3),
        ">": (1, -2), ">=": (3, -2), "*": (4, 1),
    }
    for op, pair in expected.items():
        check((root, child), ((0, 1, op, 2),), 3, col(1, 2), ((-4, *pair),))
    check((root, ()), ((0, 2, "*", 1),), 0, -3, ())
    check((root, child), ((0, 0, "<", 2),), 0, 1, ())
    check((root, child), ((0, 0, "*", 2),), 0, -4, ((9, 4, -16),))
    check((root,), (), 1, 0, ((0, 1, 0),))

    # Distinct values of the expression have identical join projections.
    a = ((1, 2, -3, 7), (1, 2, 4, 7), (1, 2, -3, 7), (-1, 3, 1, 7))
    b = ((2, 3, 1, 3), (2, 1, -1, 2), (3, 5, 1, 2))
    c = ((9, 2, -2, 0), (1, 1, -1, 0), (2, 0, 2, 1))
    d = ((1, 0, 5, 0), (2, -1, 7, 1))
    links = ((0, 1, "==", 0), (0, 1, ">=", 1), (1, 2, "!=", 1))
    x, y, z = col(0, 2), col(2, 2), col(3, 2)
    term = ("*", ("-", x, y), ("+", x, z))
    for group in range(4):
        for formula in (term, ("-", term, term), ("*", x, x), ("+", 8, y)):
            check((a, b, c, d), links, group, formula)
    check((a,), (), 0, ("*", x, col(0, 1)), ((-1, 1, 3), (1, 3, -4)))

    # Maximal depth, then 48 leaves and 47 internal nodes.
    deep = x
    for _ in range(31):
        deep = ("-", 5, deep)
    check((a,), (), 2, deep)
    factors = [col(i % 2, i % 4) for i in range(48)]
    while len(factors) > 1:
        factors = [("*", factors[i], factors[i + 1]) for i in range(0, len(factors) - 1, 2)] + (
            factors[-1:] if len(factors) % 2 else []
        )
    check((a, b), ((0, 1, "*", 0),), 3, factors[0])

    # Every tuple matches. The 2**72 choices must never be enumerated.
    tables = tuple(((0, i + 1, -i - 1, 1_000_000),) * 512 for i in range(8))
    edges = ((0, 0, "==", 0), (0, 1, "<", 1), (0, 0, "<=", 0),
             (1, 1, ">", 0), (2, 0, ">=", 0), (3, 1, "!=", 1), (2, 0, "*", 3))
    formula = ("*", ("+", col(0, 1), col(5, 2)), ("*", col(7, 3), col(3, 3)))
    check(tables, edges, 0, formula, ((0, 2**72, -(5 * 10**12) * 2**72),))
    check(tables, edges, 0, ("-", formula, formula), ((0, 2**72, 0),))


def projection_checks():
    # Three parent thresholds, 24 distinct keys and two child rows per key.
    # The grandchild constrains a different column, so the child must first
    # respect its join, then combine rows reaching the same threshold.
    parents = ((0, 7, 1, 2), (4, 3, 1, -1), (-4, -5, 3, 2))
    children = tuple((k, flag, k + flag, 3 * flag - k)
                     for k in reversed(range(-12, 12)) for flag in (0, 1))
    stocks = ((1, 8, 0, 1), (1, -2, 2, 0), (0, 3, 2, 0))
    expr = ("*", ("+", col(0, 1), col(1, 2)), ("-", col(2, 1), col(1, 3)))
    for op in ("<", "<=", ">", ">="):
        check((parents, children, stocks), ((0, 0, op, 0), (1, 1, "==", 0)), 3, expr)
        check((parents, children), ((0, 0, op, 0),), 0, -7)

    # Field three varies on every row but is invisible to this query.
    projected = tuple((i % 3, i % 4, i % 2 - 1, i) for i in range(96))
    repeated = tuple((a, b, c, a * c) for a, b, c, _ in projected)
    child = tuple((i % 4, i - 2, 0, 1) for i in range(8))
    expr = ("*", ("-", col(0, 2), col(1, 1)), ("+", col(0, 0), 1))
    check((projected, child), ((0, 1, "==", 0),), 0, expr)
    check((repeated, child), ((0, 1, "!=", 0),), 0, ("+", expr, col(0, 3)))

    # A repeated sample cannot prove that later keys are identical.
    prefix = tuple((0, i, 2, 1) for i in range(64))
    for tail in (3, 14):
        parent = prefix + tuple((i, i + 64, -2, 1) for i in range(tail))
        other = tuple((i - 4, 2, i, 0) for i in range(28))
        for op in ("<", "<=", ">", ">="):
            check((parent, other), ((0, 0, op, 0),), 1, ("+", col(0, 2), col(1, 2)))
    check((prefix + ((9, 65, 42, 1),), child), ((0, 0, ">", 0),), 0, expr)


def random_expr(rng, n, depth):
    if depth and rng.randrange(5):
        op = rng.choice(("+", "-", "*", "*"))
        return op, random_expr(rng, n, depth - 1), random_expr(rng, n, depth - 1)
    if rng.randrange(4) == 0:
        return rng.randrange(-4, 5)
    return col(rng.randrange(n), rng.randrange(4))


def random_checks():
    tested = set()
    for seed in range(500):
        rng = Random(seed)
        n = 1 + seed % 8
        keys = (-1_000_000, 0, 1_000_000) if seed % 3 == 0 else (-2, -1, 0, 1, 2)
        tables = []
        for i in range(n):
            size = rng.randint(1, 2 if n > 6 else 3)
            rows = tuple(tuple(rng.choice(keys) for _ in range(4)) for _ in range(size))
            if seed % 9 == 0:
                rows = rows[:-1] + rows[:1]
            tables.append(rows)
        if seed % 17 == 0:
            tables[rng.randrange(n)] = ()
        tables = tuple(tables)
        edges = tuple(
            (rng.randrange(i), rng.randrange(4), rng.choice(tuple(OPS)), rng.randrange(4))
            for i in range(1, n)
        )
        tested.update(op for _, _, op, _ in edges)
        expr = random_expr(rng, n, 3)
        if seed % 19 == 0:
            # Six binomials give the full 64 distributed terms.
            expr = 1
            for _ in range(6):
                part = ("-", col(rng.randrange(n), rng.randrange(4)),
                        col(rng.randrange(n), rng.randrange(4)))
                expr = ("*", expr, part)
        check(tables, edges, rng.randrange(4), expr)
    assert tested == set(OPS)


def planted_checks():
    # Set one compatible row per table, even with strict comparisons. Every
    # 64-term expression below must then run through the nonempty result path.
    delta = {"==": 0, "!=": -1, ">": -1, ">=": 0, "<": 1, "<=": 0, "*": 3}
    for seed in range(500, 620):
        rng = Random(seed)
        n = rng.randrange(3, 7)
        tables, edges, anchors = [], [], []
        for i in range(n):
            row = [rng.randint(-3, 3) for _ in range(4)]
            if i:
                p, a, b = rng.randrange(i), rng.randrange(4), rng.randrange(4)
                op = rng.choice(tuple(OPS))
                row[b] = anchors[p][a] + delta[op]
                edges.append((p, a, op, b))
            anchors.append(tuple(row))
            other = tuple(rng.randint(-3, 3) for _ in range(4))
            tables.append((other, tuple(row)) if i % 2 else (tuple(row), other))
        expr = 1
        for j in range(6):
            x, y = rng.sample(range(n), 2)
            part = ("+" if j % 2 else "-", col(x, j % 3), col(y, 3))
            expr = ("*", part, expr)
        tables, edges = tuple(tables), tuple(edges)
        expected = exhaustive(tables, edges, 2, expr)
        assert expected
        check(tables, edges, 2, expr, expected)


if __name__ == "__main__":
    hand_checks()
    projection_checks()
    random_checks()
    planted_checks()
    print("Hand checks, projection checks and 620 seeded comparisons passed")
