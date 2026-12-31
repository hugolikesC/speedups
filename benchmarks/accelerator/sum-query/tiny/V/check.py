"""Differential checks against direct selection and recursive scalar arithmetic."""

import sys
from itertools import product
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tiny import solve


def accepts(left, op, right):
    if op == "*":
        return True
    if op == "!=":
        return left != right
    if op == "==":
        return left == right
    if op == ">":
        return left > right
    if op == ">=":
        return left >= right
    if op == "<":
        return left < right
    assert op == "<="
    return left <= right


def value(expr, chosen):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return chosen[a][b]
    x, y = value(a, chosen), value(b, chosen)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def reference(tables, edges, expr):
    total = 0
    for chosen in product(*tables):
        for i, (p, a, op, b) in enumerate(edges, 1):
            if not accepts(chosen[p][a], op, chosen[i][b]):
                break
        else:
            total += value(expr, chosen)
    return total


def shape(expr):
    if type(expr) is int or expr[0] == "col":
        return 1, 1, 1
    n, d, t = shape(expr[1])
    m, e, u = shape(expr[2])
    return n + m + 1, max(d, e) + 1, t * u if expr[0] == "*" else t + u


def check(tables, edges, expr, known=None):
    assert 1 <= len(tables) <= 8 and len(edges) == len(tables) - 1
    assert max(map(len, tables)) <= 128 and prod(map(len, tables)) <= 4096
    nodes, depth, terms = shape(expr)
    assert nodes <= 95 and depth <= 32 and terms <= 64
    expected = reference(tables, edges, expr)
    if known is not None:
        assert expected == known
    actual = solve(tables, edges, expr)
    assert type(actual) is int and actual == expected, (tables, edges, expr, actual, expected)


def col(i, k=0):
    return "col", i, k


def random_expr(rng, count, depth):
    if depth == 0 or rng.randrange(4) == 0:
        if rng.randrange(3) == 0:
            return rng.choice((-1_000_000, -5, -1, 0, 1, 4, 1_000_000))
        return col(rng.randrange(count), rng.randrange(4))
    op = rng.choice(("+", "-", "*", "*"))
    left = random_expr(rng, count, depth - 1)
    # At depth four a product can use up to 16 terms times four.
    right_depth = 2 if depth == 4 and op == "*" else depth - 1
    return op, left, random_expr(rng, count, right_depth)


def random_checks():
    rng = Random(47619)
    ops = ("*", "<", ">=", "==", "!=", ">", "<=")
    for trial in range(768):
        count = rng.randrange(1, 9)
        size_left = 96
        tables = []
        for i in range(count):
            size = rng.randint(1, min(5, size_left))
            size_left //= size
            rows = []
            for _ in range(size):
                if rows and rng.randrange(5) == 0:
                    rows.append(rng.choice(rows))
                else:
                    rows.append(tuple(rng.randint(-3, 3) for _ in range(4)))
            tables.append(tuple(rows))
        if trial % 31 == 0:
            tables[rng.randrange(count)] = ()
        edges = tuple(
            (rng.randrange(i), rng.randrange(4),
             "*" if trial % 5 == 0 else rng.choice(ops), rng.randrange(4))
            for i in range(1, count)
        )
        expr = random_expr(rng, count, 3 if trial % 23 == 0 else 4)
        if trial % 23 == 0:
            expr = ("-", expr, expr)
        elif trial % 17 == 0:
            expr = ("*", col(0, 1), col(0, 1))
        check(tuple(tables), edges, expr)


def comparison_chains():
    # Every triple of edge conditions, including disconnected chains.
    tables = (
        ((-1, 4, 0, 0), (1, -2, 0, 0)),
        ((-1, 1, 0, 0), (0, 2, 0, 0)),
        ((2, 1, 0, 0), (0, 3, 0, 0)),
        ((1, 7, 0, 0), (4, -5, 0, 0)),
    )
    expr = ("*", ("+", col(0, 1), col(2, 1)), ("-", col(1, 1), col(3, 1)))
    for x, y, z in product(("==", "!=", "<", "<=", ">", ">=", "*"), repeat=3):
        check(tables, ((0, 0, x, 0), (1, 1, y, 0), (2, 1, z, 0)), expr)


def targeted_checks():
    free = (0, 0, "*", 0)
    data = ((-1, 4, 3, 2), (0, -5, 2, -2), (1, 6, 1, 0), (1, 6, 1, 0))
    for op in ("==", "!=", "<", "<=", ">", ">=", "*"):
        for parents in (data, data[:1]):
            for children in (data, data[1:2]):
                check((parents, children), ((0, 0, op, 0),),
                      ("*", ("-", col(0, 1), 2), col(1, 3)))

    check((data, data, data), (free, free), -3, -192)
    check((data, data, data), (free, free), col(0), 16)
    check((data,), (), ("*", col(0), col(0, 1)), 8)
    check((data, data), ((0, 0, ">", 2),), 12, 0)
    check(((),), (), 1, 0)
    check((data, (), data), (free, (1, 0, "==", 1)), col(2), 0)

    # An all-pass edge followed by separate filters on its two endpoints.
    edges = ((0, 2, ">=", 0), (0, 0, "<", 0), (1, 1, "<=", 1))
    check((data,) * 4, edges, ("*", ("+", col(0), col(2, 1)), ("-", col(1, 1), col(3))))

    # A later singleton prunes an earlier pair to one aligned position.
    # Its descendants can still vary independently of the remaining rows.
    tables = (data, data, data[1:2], data, data, data)
    edges = ((0, 0, "==", 0), (1, 0, "==", 0), (0, 0, "<=", 0),
             free, (3, 1, "!=", 1))
    check(tables, edges, ("*", ("+", col(0, 1), col(5)), ("-", col(3), col(4))))
    check(tables, edges, 1)

    # Independent components interleave in the table order. Both operands
    # of the last product need a common ordering, with one unused component.
    tables = (data, data, data, data, data, data)
    edges = (free, (0, 0, "<=", 0), free, (1, 0, "!=", 0), free)
    mixed = ("*", ("+", col(0, 1), col(4, 2)), ("-", col(2), col(3, 3)))
    check(tables, edges, mixed)
    check(tables, edges, ("-", mixed, mixed), 0)
    check(tables, edges, ("*", ("+", col(2), col(1)), col(4, 1)))

    # Dense limit and large exact integers.
    heavy = ((1, 1_000_000, -1_000_000, 3),) * 128
    check((heavy, heavy[:32]), ((0, 0, "==", 0),),
          ("*", col(0, 1), col(1, 2)), -4096 * 10**12)
    blocks = [col(i % 2, 1) for i in range(48)]
    while len(blocks) > 1:
        blocks = [("*", blocks[i], blocks[i + 1]) for i in range(0, len(blocks) - 1, 2)] + (
            blocks[-1:] if len(blocks) % 2 else [])
    check((heavy[:2], heavy[:3]), (free,), blocks[0], 6 * 10**288)
    deep = col(0)
    for _ in range(31):
        deep = ("-", -1, deep)
    check((data,), (), deep)
    expanded = ("+", col(0, 1), col(1, 2))
    for i in range(1, 6):
        expanded = ("*", expanded, ("-", col(i, 1), col(i + 1, 3)))
    check((data[:2],) * 8, (free,) * 7, expanded)


if __name__ == "__main__":
    targeted_checks()
    comparison_chains()
    random_checks()
    print("Passed 768 randomized trees, 343 comparison chains and targeted checks.")
