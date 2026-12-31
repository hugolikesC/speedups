"""Independent Cartesian checks for the tiny scalar solver."""

import sys
from itertools import product
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tiny import solve


OPS = ("==", "<", "<=", ">", ">=", "!=", "*")


def allowed(rows, edges):
    for i, (p, a, op, b) in enumerate(edges, 1):
        x, y = rows[p][a], rows[i][b]
        if op == "==" and x != y:
            return False
        if op == "<" and x >= y:
            return False
        if op == "<=" and x > y:
            return False
        if op == ">" and x <= y:
            return False
        if op == ">=" and x < y:
            return False
        if op == "!=" and x == y:
            return False
    return True


def value(node, rows):
    if type(node) is int:
        return node
    op, a, b = node
    if op == "col":
        return rows[a][b]
    x = value(a, rows)
    y = value(b, rows)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def formula_shape(node, n):
    if type(node) is int:
        assert abs(node) <= 1000000
        return 1, 1, 1
    op, a, b = node
    if op == "col":
        assert 0 <= a < n and 0 <= b < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    nl, dl, tl = formula_shape(a, n)
    nr, dr, tr = formula_shape(b, n)
    return 1 + nl + nr, 1 + max(dl, dr), tl * tr if op == "*" else tl + tr


def check(tables, edges, expr, hand=None):
    assert 1 <= len(tables) <= 8 and len(edges) == len(tables) - 1
    assert prod(map(len, tables)) <= 4096 and max(map(len, tables)) <= 128
    for i, (p, a, op, b) in enumerate(edges, 1):
        assert 0 <= p < i and 0 <= a < 4 and 0 <= b < 4 and op in OPS
    nodes, depth, terms = formula_shape(expr, len(tables))
    assert nodes <= 95 and depth <= 32 and terms <= 64
    answer = sum(value(expr, rows) for rows in product(*tables) if allowed(rows, edges))
    if hand is not None:
        assert answer == hand, (answer, hand)
    result = solve(tables, edges, expr)
    assert type(result) is int and result == answer, (tables, edges, expr, answer, result)


def fixed_checks():
    a = ((2, -3, 0, 7), (-4, 5, 1, -8))
    b = ((1, 2, 3, 0), (2, -4, 3, 0))
    x, y, z = ("col", 0, 0), ("col", 0, 1), ("col", 1, 0)
    free = ((0, 1, "*", 2),)
    check((a, b), free, ("*", x, y), -52)
    check((a, b), free, ("*", x, z), -6)
    check((a, b), free, ("*", x, x), 40)
    check((a, b), free, ("-", -7, x), -24)
    check((a, b), free, ("-", ("*", x, z), ("*", z, x)), 0)
    check((a, b), ((0, 2, ">", 2),), -7, 0)
    check((a, b), ((0, 0, "==", 0),), -3, -3)
    check((a, b), ((0, 0, "==", 0),), ("-", 0, z), -2)

    # An unused singleton still constrains the result. Equal physical rows
    # occur on both sides of strict and inclusive comparisons.
    parent = ((1, 0, -1, 0), (2, 1, 0, 0), (2, 5, 1, 0))
    child = ((0, 0, -8, -1), (0, 1, 2, 0), (0, 1, 2, 0), (0, 1, 4, 1))
    w = ("col", 1, 2)
    formulas = (
        5, x, w, ("*", y, w), ("-", y, w), ("-", w, y),
        ("+", w, x), ("*", w, w), ("-", x, y), ("+", x, -2),
    )
    for op in OPS:
        for t in (parent, parent[1:2]):
            for u in (child, child[1:2]):
                for formula in formulas:
                    check((t, u), ((0, 2, op, 3),), formula)

    # A fixed row can constrain both its own parent and a later child.
    # A second independent root must still respect its child comparison.
    full = (parent, child, parent, child[:1], child, parent, child[:1], child[:2])
    links = (
        (0, 2, "==", 3), (0, 1, ">", 2), (1, 0, "!=", 2),
        (2, 1, "<=", 1), (1, 3, "*", 2), (5, 2, ">=", 3), (3, 3, "<", 3),
    )
    # The three outer rows admit 4, 14 and 7 choices respectively,
    # each repeated for the three rows of the independent root.
    for formula, hand in (
        (-1, -75), (x, 138), (w, 72), (("col", 7, 2), 150),
        (("*", ("+", w, y), ("col", 4, 2)), 360),
    ):
        check(full, links, formula, hand)
    check(tuple(t[:1] for t in full), links, x, 0)

    edges = ((0, 0, "==", 1), (0, 1, "<=", 2), (1, 3, "!=", 0))
    for i in range(4):
        tables = [a, b, b, a]
        tables[i] = ()
        check(tuple(tables), edges, ("+", x, ("col", 3, 2)), 0)
    check(((),), (), 9, 0)
    check((a * 64, b * 16), free, -2, -8192)
    check((a * 64, b * 16), ((0, 0, "==", 0),), ("*", x, z), 4096)

    big = ((1000000, 2, 0, -1000000), (-1000000, -3, 7, 999999))
    power = x
    for _ in range(31):
        power = ("*", power, x)
    check((big,), (), power, 2 * 1000000**32)
    parts = [("+", ("col", i, 0), ("col", i, 1)) for i in range(6)]
    parts += [("col", j % 8, 3) for j in range(36)]
    while len(parts) > 1:
        parts = [("*", parts[j - 1], parts[j]) for j in range(1, len(parts), 2)] + (
            parts[-1:] if len(parts) % 2 else []
        )
    formula = parts[0]
    assert formula_shape(formula, 8)[::2] == (95, 64)
    check((big,) * 8, free * 7, formula)


def random_checks():
    rng = Random(48191)

    def tree(n, depth):
        if not depth or rng.randrange(4) == 0:
            if rng.randrange(3) == 0:
                return rng.randint(-4, 4)
            return ("col", rng.randrange(n), rng.randrange(4))
        left = tree(n, depth - 1)
        right = left if rng.randrange(6) == 0 else tree(n, depth - 1)
        return (rng.choice(("+", "-", "*")), left, right)

    for trial in range(800):
        n = rng.randint(1, 8)
        tables = []
        limit = 256
        for i in range(n):
            size = rng.randint(1, min(4, limit))
            limit //= size
            rows = tuple(tuple(rng.randint(-2, 2) for _ in range(4)) for _ in range(size))
            if rng.randrange(5) == 0:
                rows = rows[:1] * size
            tables.append(rows)
        if trial % 37 == 0:
            tables[rng.randrange(n)] = ()
        edges = tuple(
            (rng.randrange(i), rng.randrange(4),
             "*" if trial % 5 == 0 else rng.choice(OPS), rng.randrange(4))
            for i in range(1, n)
        )
        expr = tree(n, rng.randint(0, 3))
        if trial % 13 == 0:
            expr = ("-", expr, expr)
        check(tuple(tables), edges, expr)


if __name__ == "__main__":
    fixed_checks()
    random_checks()
