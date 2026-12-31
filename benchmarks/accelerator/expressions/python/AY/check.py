"""Exercise all join orientations and compare with physical row enumeration."""

import os
import sys
from itertools import product
from math import prod
from random import Random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from candidate import solve

OPS = ("==", "!=", "<", "<=", ">", ">=", "*")


def holds(left, op, right):
    if op == "==":
        return left == right
    if op == "!=":
        return left != right
    if op == "<":
        return left < right
    if op == ">":
        return left > right
    if op == "<=":
        return left <= right
    if op == ">=":
        return left >= right
    assert op == "*"
    return True


def evaluate(expr, choice):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return choice[a][b]
    x = evaluate(a, choice)
    y = evaluate(b, choice)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def exhaustive(tables, edges, group, expr):
    assert prod(max(1, len(t)) for t in tables) <= 4096
    groups = {}
    for rows in product(*tables):
        if all(holds(rows[p][a], op, rows[i][b])
               for i, (p, a, op, b) in enumerate(edges, 1)):
            groups.setdefault(rows[0][group], []).append(evaluate(expr, rows))
    return tuple((key, len(v), sum(v)) for key, v in sorted(groups.items()))


def compare(tables, edges, group, expr, expected=None):
    if expected is None:
        expected = exhaustive(tables, edges, group, expr)
    actual = solve(tables, edges, group, expr)
    assert type(actual) is tuple
    for entry in actual:
        assert type(entry) is tuple and len(entry) == 3
        assert all(type(v) is int for v in entry) and entry[1] > 0
    assert actual == expected, (tables, edges, group, expr, actual, expected)
    return actual


def orientations():
    parent = tuple((3, x, 8, -7) for x in (2, -2, 0, 3, -6, 8))
    child = tuple((1 << i, 9, x, 4) for i, x in enumerate((-2, -2, 0, 2, 2, 4)))
    at_zero = {"==": (1, 4), "!=": (5, 59), "<": (3, 56), "<=": (4, 60),
               ">": (2, 3), ">=": (3, 7), "*": (6, 63)}
    for op, wanted in at_zero.items():
        edge = ((0, 1, op, 2),)
        result = compare((parent, child), edge, 1, ("col", 1, 0))
        assert (0, *wanted) in result
        for secondary in (child[:1], child[::2], child * 6, child[1:] * 2):
            for primary in (parent[2:3] * 4, parent * 4, parent[:3], parent[-2:]):
                compare((primary, secondary), edge, 1,
                        ("-", ("*", ("col", 1, 0), ("col", 1, 2)), ("col", 0, 1)))


def thresholds():
    # Noncontiguous and repeated comparison cuts, including gaps in the keys.
    for offset in (-20, -1, 0, 1, 20):
        parent = tuple((x + offset, 2 * x, x % 2, 0) for x in (-2, 0, 2, 0, -2))
        child = tuple((i % 5 - 2, x, i, -2 * i)
                      for i, x in enumerate((5, -3, 7, -3, 1, 2, -2, 5) * 3))
        for op in OPS:
            expr = ("-", ("*", ("col", 0, 1), ("col", 1, 0)), ("col", 1, 3))
            compare((parent, child), ((0, 0, op, 1),), 2, expr)


def formulas():
    x = ("col", 0, 0)
    y = ("col", 0, 1)
    rows = ((-2, 7, 0, -1), (2, -7, 0, -1), (3, 4, 0, 6))
    compare((rows,), (), 3, ("*", x, y), ((-1, 2, -28), (6, 1, 12)))
    compare((rows,), (), 3, ("-", ("*", x, y), ("*", y, x)),
            ((-1, 2, 0), (6, 1, 0)))
    compare((rows,), (), 3, ("*", x, ("*", x, y)))
    compare((rows, ()), ((0, 0, "*", 0),), 1, 5, ())
    compare(((),), (), 0, y, ())
    # The same conditional sibling counts multiply several local terms.
    siblings = ((0, 0, "<", 0), (0, 1, "!=", 0))
    expr = ("+", ("-", x, y), ("*", x, y))
    compare((rows, rows, rows), siblings, 3, expr)
    compare((rows, rows, rows), siblings, 3, ("-", expr, expr))
    independent = ((0, 2, "*", 0), (0, 0, "*", 0))
    compare((rows, rows, rows), independent, 3, ("+", 5, ("col", 2, 0)))
    # Exactly 64 distinct terms, some fields shared across subtrees.
    tables = (rows[:2],) * 8
    edges = ((0, 0, "<=", 0), (0, 2, "==", 2), (1, 0, "!=", 1),
             (2, 1, ">=", 1), (0, 3, "*", 1), (1, 0, "<", 1), (4, 1, ">", 0))
    expr = 1
    for i in range(6):
        expr = ("*", expr, ("+", ("col", i, 0), ("col", i + 2, 1)))
    compare(tables, edges, 3, expr)
    power = ("*", ("col", 7, 3), ("*", ("col", 7, 3), ("col", 7, 3)))
    for _ in range(4):
        power = ("*", power, power)
    compare(tables, edges, 0, power)
    mixed = ("*", ("*", ("col", 0, 0), ("col", 0, 0)), ("*", y, y))
    compare((rows,), (), 3, mixed)


def tiny(seed):
    rng = Random(seed)
    n = rng.randrange(1, 7)
    edges = tuple((rng.randrange(i), rng.randrange(4), OPS[(seed + i) % 7], rng.randrange(4))
                  for i in range(1, n))
    pool = (-1_000_000, -1, 0, 1, 1_000_000) if seed % 3 else (-2, -1, 0, 0, 1, 2)
    tables = []
    for i in range(n):
        rows = []
        for j in range(rng.randint(1, 4)):
            if j and rng.randrange(5) == 0:
                rows.append(rows[0])
                continue
            row = [rng.choice(pool) for _ in range(4)]
            if j == 0 and seed % 2:
                row = [rng.randint(-4, 4) for _ in range(4)]
                if i:
                    p, a, op, b = edges[i - 1]
                    offset = {"<": 1, ">": -1, "!=": 1}.get(op, 0)
                    row[b] = tables[p][0][a] + offset
            rows.append(tuple(row))
        tables.append(tuple(rows))
    if seed % 23 == 0:
        tables[rng.randrange(n)] = ()

    def column():
        return "col", rng.randrange(n), rng.randrange(4)

    def formula(depth):
        if depth == 0 or rng.randrange(7) == 0:
            return column() if rng.randrange(4) else rng.choice(pool)
        return rng.choice(("+", "-", "*", "*")), formula(depth - 1), formula(depth - 1)

    x = column()
    kind = seed % 13
    if kind == 0:
        expr = rng.choice(pool)
    elif kind == 1:
        expr = x
    elif kind == 2:
        expr = ("-", x, x)
    elif kind == 3:
        expr = ("*", ("*", x, x), formula(3))
    else:
        expr = formula(3)
    compare(tuple(tables), edges, rng.randrange(4), expr)


def large_counts():
    # Each child j has exactly j smaller parent keys. No pairs are generated.
    size = 16_384
    numbered = tuple((i, 0, 7, 0) for i in range(size))
    expected = ((7, size * (size - 1) // 2, size * (size - 1) * (2 * size - 1) // 6),)
    compare((numbered, numbered), ((0, 0, "<", 0),), 2, ("col", 1, 0), expected)

    n = 512
    count = n ** 8
    assert count > 2 ** 64
    root = ((0, -1_000_000, 6, 9),) * n
    child_keys = (0, -1, 1, 0, -1, 0, 7)
    tables = (root,) + tuple(((key, 1_000_000, 8, 2),) * n for key in child_keys)
    edges = tuple((0, 0, op, 0) for op in OPS)
    expr = ("+", ("*", ("col", 0, 1), ("col", 7, 1)), -8)
    compare(tables, edges, 3, expr, ((9, count, (-10**12 - 8) * count),))
    compare(tables, edges, 3, 0, ((9, count, 0),))

    # Two disjoint equal-key paths through eight tables.
    rows = ((-1, -3, 0, 1), (1, 5, 0, -1)) * n
    chain = tuple((i, 0, "==", 0) for i in range(7))
    compare((rows,) * 8, chain, 0, ("*", ("col", 0, 1), ("col", 7, 1)),
            ((-1, count, 9 * count), (1, count, 25 * count)))


if __name__ == "__main__":
    orientations()
    thresholds()
    formulas()
    for seed in range(640):
        tiny(seed)
    large_counts()
