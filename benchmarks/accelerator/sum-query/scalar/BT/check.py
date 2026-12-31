"""Deterministic tests for the scalar solver. Only tiny joins use a product."""

from itertools import product
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


OPS = ("==", "!=", "<", "<=", ">", ">=", "*")


def matches(x, op, y):
    if op == "==":
        return x == y
    if op == "!=":
        return x != y
    if op == "<":
        return x < y
    if op == "<=":
        return x <= y
    if op == ">":
        return x > y
    if op == ">=":
        return x >= y
    assert op == "*"
    return True


def value(expr, selection):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return selection[a][b]
    x = value(a, selection)
    y = value(b, selection)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def direct(tables, edges, expr):
    total = 0
    for rows in product(*tables):
        for i, (p, a, op, b) in enumerate(edges, 1):
            if not matches(rows[p][a], op, rows[i][b]):
                break
        else:
            total += value(expr, rows)
    return total


def size(expr):
    if type(expr) is int or expr[0] == "col":
        return 1, 1, 1
    op, left, right = expr
    a, b, c = size(left)
    x, y, z = size(right)
    return a + x + 1, max(b, y) + 1, c * z if op == "*" else c + z


def compare(tables, edges, expr):
    n, depth, terms = size(expr)
    assert n <= 95 and depth <= 32 and terms <= 64
    expected = direct(tables, edges, expr)
    actual = solve(tables, edges, expr)
    assert type(actual) is int and actual == expected, (tables, edges, expr, actual, expected)


def col(table, field):
    return "col", table, field


def combine(op, items):
    if len(items) == 1:
        return items[0]
    mid = len(items) // 2
    return op, combine(op, items[:mid]), combine(op, items[mid:])


def targeted():
    a = ((0, 1, 2, -2), (2, -4, 1, 2), (2, -4, 1, 2), (-1, 3, 1, 0))
    b = ((-1, -2, -3, 1), (1, 0, 0, 2), (2, 1, 4, -1), (2, 1, -4, 1))
    x, y, u, v = col(0, 1), col(0, 2), col(1, 2), col(1, 3)
    # Several outside coefficients share the same two inside monomials.
    shared = ("+", ("+", ("*", x, u), ("*", y, v)), ("*", ("*", x, y), ("+", u, v)))
    for op in OPS:
        for first, second in ((a, b), (b, a), (a[:1], b), (b, a[:1])):
            for expr in (1, -4, u, ("+", u, x), ("*", x, u), shared,
                         ("-", col(0, 0), col(1, 0)),
                         ("+", ("*", x, u), ("+", ("*", y, v), -3))):
                compare((first, second), ((0, 0, op, 0),), expr)

    # All thresholds equal, a single child key, then equal endpoints
    # around a different middle threshold. Keep a conditional sibling.
    uniform = ((2, -1, -2, 4), (2, 1, 2, 1), (2, 1, 4, 2))
    mixed = (uniform[0], a[0], uniform[2])
    for op in OPS:
        for first, second in ((uniform, a), (mixed, uniform), (mixed, b)):
            for expr in (-1, x, u, shared, ("+", x, u), ("*", shared, col(2, 1))):
                compare((first, second, a), ((0, 0, op, 0), (0, 1, ">", 0)), expr)
        compare((a[:1], b[:1]), ((0, 0, op, 0),), ("+", x, u))

    # The total child sum is zero, but exclusion at key 1 leaves -5.
    left = ((1, 0, 0, 0), (3, 0, 0, 0))
    right = ((1, 5, 0, 0), (2, -5, 0, 0))
    assert solve((left, right), ((0, 0, "!=", 0),), col(1, 1)) == -5
    # Shared counts, disconnected branches and a later conditional descendant.
    forest = ((0, 0, "!=", 0), (1, 2, "*", 0), (2, 1, "<=", 0),
              (1, 0, ">", 3), (4, 0, "*", 0))
    terms = [("+", col(i, 1), col((i + 1) % 6, 2)) for i in range(6)]
    expanded = combine("*", terms)
    assert size(expanded)[2] == 64
    compare((a, b, a, b, a, b), forest, expanded)
    compare((a, b, a, b, a, b), forest, ("+", shared, col(2, 3)))
    compare((a, b, a, b, a, b), forest, ("-", shared, shared))
    compare((a, (), a, b, a, b), forest, -2)
    # Products of sums force simultaneous requests through multiple
    # branches, with no singleton substitution or initially empty tables.
    for j in range(28):
        edges = tuple((j % i, 0, OPS[(i + j) % len(OPS)], 0)
                      for i in range(1, 8))
        parts = [("+" if (i + j) % 2 else "-", col(i, 1), col(7 - i, 3))
                 for i in range(6)]
        compare((a[:2], b[:2]) * 4, edges, combine("*", parts))
    # One row contributes all 48 references to one packed exponent.
    repeated = combine("*", [col(0, 3)] * 48)
    assert size(repeated)[0] == 95
    compare((a, b), ((0, 1, ">=", 2),), repeated)


def random_expr(rng, n, depth):
    if not depth or rng.randrange(5) == 0:
        if rng.randrange(5) == 0:
            return rng.choice((-1000000, -3, 0, 1, 1000000))
        return col(rng.randrange(n), rng.randrange(4))
    left = random_expr(rng, n, depth - 1)
    right = left if rng.randrange(6) == 0 else random_expr(rng, n, depth - 1)
    return rng.choice(("+", "-", "*", "*")), left, right


def random_cases():
    rng = Random(148291)
    for i in range(800):
        n = rng.randint(1, 8)
        tables = []
        empty = rng.randrange(n) if i % 19 == 0 else -1
        for table in range(n):
            rows = []
            for _ in range(0 if empty == table else rng.randint(1, 3)):
                if rows and rng.randrange(4) == 0:
                    rows.append(rng.choice(rows))
                else:
                    rows.append(tuple(rng.randint(-2, 2) for _ in range(4)))
            tables.append(tuple(rows))
        edges = tuple((rng.randrange(child), rng.randrange(4),
                       rng.choice(OPS + ("*", "==", "!=")), rng.randrange(4))
                      for child in range(1, n))
        expr = random_expr(rng, n, 3)
        if i % 11 == 0:
            expr = ("-", expr, expr)
        elif i % 7 == 0:
            expr = ("+", expr, ("*", col(0, 2), col(0, 2)))
        compare(tuple(tables), edges, expr)


def independent_bound():
    # Eight independent choices among 2**14 rows. Each term uses six
    # copies of the same field per table, so every sign vanishes.
    m = 1000000
    big = ((m, 0, 1, 0), (-m, 0, 2, 0)) * 8192
    edges = tuple((i, 0, "*", 0) for i in range(7))
    expr = combine("*", [col(i, 0) for i in range(8) for _ in range(6)])
    assert size(expr)[0] == 95
    got = solve((big,) * 8, edges, expr)
    assert type(got) is int and got == (1 << 112) * m ** 48


if __name__ == "__main__":
    targeted()
    random_cases()
    independent_bound()
    print("Passed relation and algebra cases, 800 random trees and the 2**112 selection bound.")
