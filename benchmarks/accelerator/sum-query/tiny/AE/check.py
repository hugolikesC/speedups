"""Independent exhaustive checks for the bounded scalar interface."""

import sys
from itertools import product
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tiny import solve


def allowed(left, op, right):
    if op == "*":
        return True
    if op == "==":
        return left == right
    if op == "!=":
        return left != right
    if op == ">":
        return left > right
    if op == ">=":
        return left >= right
    if op == "<":
        return left < right
    assert op == "<="
    return left <= right


def value(expr, selection):
    if isinstance(expr, int):
        return expr
    op, a, b = expr
    if op == "col":
        return selection[a][b]
    x, y = value(a, selection), value(b, selection)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def verify(tables, edges, expr):
    assert max(map(len, tables)) <= 128
    assert prod(max(1, len(t)) for t in tables) <= 4096
    expected = 0
    for chosen in product(*tables):
        if all(allowed(chosen[p][a], op, chosen[c][b])
               for c, (p, a, op, b) in enumerate(edges, 1)):
            expected += value(expr, chosen)
    actual = solve(tables, edges, expr)
    assert type(actual) is int and actual == expected, (tables, edges, expr, actual, expected)
    return actual


def col(i, j):
    return "col", i, j


def orientations():
    pivot = ((2, 20, -3, 9),)
    points = ((0, 2, 3, 100), (4, 5, 2, 10), (8, 1, 1, 1), (3, 7, 2, 20))
    for op, reverse, total in (
        ("==", "==", 30), ("!=", "!=", 101), ("<", ">", 100),
        ("<=", ">=", 130), (">", "<", 1), (">=", "<=", 31), ("*", "*", 131)
    ):
        assert verify((pivot, points), ((0, 0, op, 2),), col(1, 3)) == total
        assert verify((points, pivot), ((0, 2, reverse, 0),), col(0, 3)) == total
        verify((pivot, points[:1]), ((0, 0, op, 2),), ("-", col(0, 2), col(1, 3)))
        verify((pivot * 2, points), ((0, 0, op, 2),), -3)


def special():
    a = ((-3, 3, 0, 1), (2, 2, 1, -1), (2, 2, 1, -1), (3, 2, 2, 2))
    b = ((2, -1, -1, 4),)
    free = (0, 0, "*", 0)
    verify(((),), (), 7)
    verify((a, (), b), (free, free), col(0, 2))
    assert verify((a, b, a), (free, free), 11) == 176
    assert verify((a, b, a), (free, free), col(0, 0)) == 16
    assert verify((a, b, a), (free, free), ("*", col(1, 0), col(1, 3))) == 128
    # Two later singletons simultaneously constrain the same earlier choice.
    tables = (a, a, b, b, a)
    edges = (free, (0, 0, ">=", 0), (0, 2, "<", 0), (1, 2, "==", 2))
    x = ("*", ("+", col(0, 0), col(2, 0)), ("-", col(4, 3), col(1, 0)))
    verify(tables, edges, x)
    assert verify(tables, edges, ("-", x, x)) == 0
    verify(tables, edges, ("*", col(0, 0), col(0, 0)))
    verify(tables, edges, -1)
    assert verify((b, a, b), (free, (0, 0, "<", 0)), -4) == 0
    assert verify((b, a, b), (free, (0, 0, "==", 0)), -4) == -16
    verify((a, a), (free,), ("*", col(0, 0), col(0, 1)))
    verify((a, a), (free,), ("+", col(0, 0), col(1, 0)))
    verify((a, a), (free,), ("*", col(0, 0), col(1, 0)))
    # A repeated physical table still supplies independent choices at two positions.
    leaves = (3, -2, 0, col(0, 0), col(0, 1), col(1, 0), col(2, 3))
    for op in ("+", "-", "*"):
        for left, right in product(leaves, repeat=2):
            verify((a, a, b), (free, free), (op, left, right))


def limits():
    free = (0, 0, "*", 0)
    high = ((1_000_000, -1, 0, 1_000_000),)
    # 48 leaves and 47 binary operations.
    expression = col(7, 3)
    for _ in range(4):
        expression = ("*", expression, expression)
    expression = ("*", expression, ("*", expression, expression))
    assert verify((high,) * 8, (free,) * 7, expression) == 1_000_000 ** 48
    assert verify((high,) * 7 + (high * 2,), (free,) * 7, expression) == 2 * 1_000_000 ** 48
    term = ("+", col(0, 0), col(1, 1))
    expression = term
    for _ in range(5):
        expression = ("*", expression, term)
    assert verify((high * 128, high * 32), (free,), expression) == 4096 * 999_999 ** 6
    deep = col(3, 0)
    for i in range(31):
        deep = ("-", i, deep)
    verify((high * 2,) * 8, (free,) * 7, deep)


def random_case(seed):
    rng = Random(seed)
    n = rng.randint(1, 8)
    pool = rng.choice(((-1, 0, 1), (0, 0, 0, 1), (-1_000_000, -7, 5, 1_000_000)))
    remaining = 4096
    tables = []
    for _ in range(n):
        size = 1 if seed % 11 == 0 else min(remaining, rng.choice((1, 1, 2, 3, 4)))
        remaining //= size
        rows = []
        for _ in range(size):
            if rows and rng.randrange(4) == 0:
                rows.append(rng.choice(rows))
            else:
                rows.append(tuple(rng.choice(pool) for _ in range(4)))
        tables.append(tuple(rows))
    if seed % 29 == 0:
        tables[rng.randrange(n)] = ()
    ops = ("*",) if seed % 7 == 0 else ("==", "!=", ">", "<", ">=", "<=", "*")
    edges = tuple((rng.randrange(i), rng.randrange(4), rng.choice(ops), rng.randrange(4))
                  for i in range(1, n))

    def formula(leaves):
        if leaves == 1:
            return rng.choice(pool) if rng.randrange(4) == 0 else col(rng.randrange(n), rng.randrange(4))
        cut = rng.randrange(1, leaves)
        return rng.choice(("+", "-", "*", "*")), formula(cut), formula(leaves - cut)

    # Eleven leaves have at most 54 terms under full distribution.
    expr = formula(rng.randint(1, 11))
    if seed % 13 == 0:
        part = formula(4)
        expr = ("-" if seed % 2 else "*", part, part)
    verify(tuple(tables), edges, expr)


if __name__ == "__main__":
    orientations()
    special()
    limits()
    for seed in range(768):
        random_case(seed)
    print("Passed fixed checks and 768 seeded comparisons.")
