"""Compare tiny scalar sums with independent exhaustive evaluation."""

from itertools import product
from math import prod
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tiny import solve


def accepts(x, op, y):
    if op == "*":
        return True
    if op == "<":
        return x < y
    if op == "<=":
        return x <= y
    if op == "==":
        return x == y
    if op == ">":
        return x > y
    if op == ">=":
        return x >= y
    assert op == "!="
    return x != y


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, left, right = expr
    if op == "col":
        return rows[left][right]
    x = evaluate(left, rows)
    y = evaluate(right, rows)
    if op == "-":
        return x - y
    if op == "+":
        return x + y
    assert op == "*"
    return x * y


def verify(tables, edges, expr):
    assert len(tables) == len(edges) + 1 <= 8
    assert max(map(len, tables)) <= 128
    assert prod(map(len, tables)) <= 4096
    expected = 0
    for rows in product(*tables):
        for i, (parent, a, op, b) in enumerate(edges, 1):
            if not accepts(rows[parent][a], op, rows[i][b]):
                break
        else:
            expected += evaluate(expr, rows)
    actual = solve(tables, edges, expr)
    assert type(actual) is int and expected == actual, (tables, edges, expr, expected, actual)


def random_checks():
    rng = Random(571943)
    ops = ("*", "==", "!=", "<", ">", "<=", ">=")
    numbers = (-1000000, -5, -1, 0, 0, 1, 3, 1000000)

    def make_expr(indices, depth):
        if not depth or rng.randrange(5) == 0:
            if rng.randrange(4) == 0:
                return rng.choice(numbers)
            return "col", rng.choice(indices), rng.randrange(4)
        x = make_expr(indices, depth - 1)
        y = x if rng.randrange(5) == 0 else make_expr(indices, depth - 1)
        return rng.choice(("+", "-", "*")), x, y

    for trial in range(800):
        n = rng.randint(1, 8)
        mode = trial % 11
        tables = []
        for i in range(n):
            count = 1 if mode == 0 else rng.randint(1, 3 if n >= 7 else 4)
            rows = []
            for _ in range(count):
                if rows and rng.randrange(4) == 0:
                    rows.append(rows[0])
                else:
                    rows.append(tuple(rng.choice(numbers) for _ in range(4)))
            tables.append(tuple(rows))
        if prod(map(len, tables)) > 4096:
            tables[-1] = tables[-1][:1]
        if mode == 1:
            tables[rng.randrange(n)] = ()
        edges = tuple(
            (rng.randrange(i), rng.randrange(4), "*" if mode == 2 else rng.choice(ops), rng.randrange(4))
            for i in range(1, n)
        )
        focus = ("col", rng.randrange(n), rng.randrange(4))
        expr = make_expr(range(n), 3)
        if mode == 3:
            expr = rng.choice(numbers)
        elif mode == 4:
            expr = focus
        elif mode == 5:
            expr = ("*", focus, focus)
        elif mode == 6:
            expr = ("+", ("-", expr, expr), focus)
        elif mode == 7:
            expr = ("-", ("col", n - 1, 2), ("col", 0, 1))
        elif mode == 8:
            expr = make_expr((n - 1,), 3)
        elif mode == 9:
            expr = ("*", ("+", focus, 2), ("-", 1, expr))
        verify(tuple(tables), edges, expr)


def targeted():
    ops = ("==", "!=", "<", "<=", ">", ">=", "*")
    a = ((-2, 2, 4, 7), (0, 1, 0, 3), (1, 1, -2, 2))
    b = ((5, -2, 3, 4), (-1, 0, 1, 2), (-1, 0, 1, 2), (0, 3, 1, -3))
    c = ((1, 1, 1, 1), (1, 2, 2, 2), (5, 3, 3, -5))
    left, right = ("col", 0, 2), ("col", 2, 3)
    # All edge orientations, with and without descendant multiplicities.
    for op, other in product(ops, repeat=2):
        edges = ((0, 0, op, 1), (1, 2, other, 0))
        for expr in (-3, left, right, ("*", left, right), ("col", 1, 2)):
            verify((a, b, c), edges, expr)

    # One filter can face either way. A copied column must stay on its row.
    other = ("col", 1, 3)
    for op in ops:
        for expr in (8, left, other, ("-", other, left), ("*", left, other)):
            verify((a, b), ((0, 0, op, 1),), expr)
    for op in ("+", "-", "*"):
        cross = ((0, 2, "*", 3), (1, 1, "*", 1))
        verify((a, b, c), cross, (op, right, left))
        verify((a, b, c), cross, (op, left, ("col", 0, 1)))

    # An unseen central row ties two observed leaves together. The last
    # independent component still contributes its own filtered count.
    edges = ((0, 0, "<", 2), (0, 1, ">=", 1), (0, 0, "!=", 3),
             (1, 0, "*", 3), (4, 0, "==", 1))
    expr = ("*", ("col", 1, 3), ("-", right, ("col", 1, 1)))
    verify((a, b, c, b, a, b), edges, expr)
    verify((a, b, c, b, a, b), edges, ("-", expr, expr))
    verify((a, b, c, b, a, b), edges, ("-", ("*", 12, -9), -108))
    for k in range(6):
        inputs = [a, b, c, b, a, b]
        inputs[k] = ()
        verify(tuple(inputs), edges, expr)

    # Six binomials expand to 64 terms. The second formula has depth 32.
    six = 1
    for i in range(6):
        six = ("*", six, ("+", ("col", i, i % 4), -1000000))
    verify((a, b, c, b, a, b), ((0, 0, "*", 0),) * 5, six)
    deep = left
    for _ in range(31):
        deep = ("*", deep, -1000000)
    verify((a,), (), deep)
    verify((a[:1], b[:1]), ((0, 0, "==", 1),), deep)

    # A balanced 95-node sum uses repeated fields from different tables.
    terms = [("col", i % 3, i % 4) for i in range(48)]
    while len(terms) > 1:
        next_terms = [("+", terms[i], terms[i + 1]) for i in range(0, len(terms) - 1, 2)]
        if len(terms) % 2:
            next_terms.append(terms[-1])
        terms = next_terms
    verify((a, b, c), ((0, 0, "<=", 1), (1, 2, "!=", 0)), terms[0])

    # Full tiny budget, shared row identities and multiple counting paths.
    many = tuple((i % 9, i - 42, i % 5, 1) for i in range(128))
    small = ((3, -1, 1, -2),) * 32
    for op in ops:
        for expr in (-1, ("col", 1, 3), left, ("*", left, ("col", 1, 3))):
            verify((many, small), ((0, 0, op, 0),), expr)


if __name__ == "__main__":
    random_checks()
    targeted()
    print("800 random trees and all targeted checks passed.")
