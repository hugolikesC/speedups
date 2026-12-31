"""Small exhaustive scalar sums and closed forms for large joins."""

import sys
from itertools import product
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


OPS = ("==", "!=", "<", "<=", ">", ">=", "*")
REVERSE = ("==", "!=", ">", ">=", "<", "<=", "*")
LIMIT = 1_000_000


def matches(x, op, y):
    if op == "*":
        return True
    if op == "==":
        return x == y
    if op == "!=":
        return x != y
    if op == "<":
        return x < y
    if op == ">":
        return x > y
    if op == "<=":
        return x <= y
    assert op == ">="
    return x >= y


def evaluate(e, rows):
    if type(e) is int:
        return e
    op, a, b = e
    if op == "col":
        return rows[a][b]
    x, y = evaluate(a, rows), evaluate(b, rows)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def direct(tables, edges, expr):
    total = 0
    for rows in product(*tables):
        for j, (p, a, op, b) in enumerate(edges, 1):
            if not matches(rows[p][a], op, rows[j][b]):
                break
        else:
            total += evaluate(expr, rows)
    return total


def column(i, k):
    return "col", i, k


def shape(e):
    if type(e) is int or e[0] == "col":
        return 1, 1, 1
    a, b, c = shape(e[1])
    d, f, g = shape(e[2])
    return a + d + 1, max(b, f) + 1, c * g if e[0] == "*" else c + g


def check_case(tables, edges, expr, tag):
    assert prod(map(len, tables)) <= 2048
    nodes, depth, terms = shape(expr)
    assert nodes <= 95 and depth <= 32 and terms <= 64
    expected = direct(tables, edges, expr)
    result = solve(tables, edges, expr)
    assert type(result) is int and result == expected, (tag, tables, edges, expr, expected, result)
    return result


def random_case(seed):
    rng = Random(seed)
    n = 1 + seed % 8
    edges = []
    # Keep a compatible spine of rows for many cases, so restrictive filters
    # still exercise arithmetic, deep branches and sibling products.
    spine = []
    for i in range(n):
        row = [rng.randint(-4, 4) for _ in range(4)]
        if i:
            parent = (0, i - 1, rng.randrange(i))[seed % 3]
            a, b = rng.randrange(4), rng.randrange(4)
            op = OPS[(seed + 3 * i) % len(OPS)] if seed % 11 else "*"
            edges.append((parent, a, op, b))
            if seed % 5 and op != "*":
                step = {"==": 0, "<=": 0, ">=": 0, "<": 1, ">": -1, "!=": 1}[op]
                row[b] = spine[parent][a] + step
        spine.append(tuple(row))
    tables = []
    values = (-LIMIT, -4, -2, -1, 0, 0, 1, 2, 4, LIMIT)
    for i, row in enumerate(spine):
        rows = [row]
        for _ in range(rng.randrange(3 if i < 4 else 2)):
            if rng.randrange(4) == 0:
                rows.append(row)
            else:
                rows.append(tuple(rng.choice(values) for _ in range(4)))
        if seed % 17 == 0 and i == seed % n:
            rows.clear()
        rng.shuffle(rows)
        tables.append(tuple(rows))

    def tree(depth):
        if depth == 0 or rng.randrange(5) == 0:
            if rng.randrange(4):
                return column(rng.randrange(n), rng.randrange(4))
            return rng.choice(values)
        return rng.choice(("+", "-", "*")), tree(depth - 1), tree(depth - 1)

    x = column(rng.randrange(n), rng.randrange(4))
    y = column(rng.randrange(n), rng.randrange(4))
    delta = ("-", x, y)
    form = seed % 13
    if form == 0:
        expr = rng.choice(values)
    elif form == 1:
        expr = ("*", delta, delta)
    elif form == 2:
        expr = ("-", ("*", x, y), ("*", y, x))
    elif form == 3:
        expr = ("+", ("*", x, x), ("-", ("*", x, y), -7))
    elif form == 4:
        expr = ("*", ("+", tree(2), x), ("-", tree(2), y))
    elif form == 5:
        expr = ("*", x, ("*", x, x))
    else:
        expr = tree(3)
    return tuple(tables), tuple(edges), expr


def orientations():
    first = ((-2, 3, 2, 0), (0, -1, 0, 0), (2, 4, 1, 0), (2, -4, 1, 0))
    second = ((2, 0, 1, 1), (-3, 2, -1, 2), (3, -2, 5, -1), (3, -2, 5, -1))
    for op, back in zip(OPS, REVERSE):
        for many in (False, True):
            def expression(i, j):
                p, q = column(i, 1), column(j, 2)
                term = ("*", p, q)
                return ("+", term, ("-", ("*", q, q), 2)) if many else term

            forward = check_case((first, second), ((0, 0, op, 1),), expression(0, 1), op)
            reverse = check_case((second, first), ((0, 1, back, 0),), expression(1, 0), back)
            assert forward == reverse
        check_case((first * 34, second), ((0, 0, op, 1),), ("-", column(1, 0), 2), "ranks")
        check_case((first[:2], second * 4), ((0, 0, op, 1),), column(1, 0), "small probe")


def thresholds():
    parents = tuple((x, i - 2, 0, 0) for i, x in enumerate((3, -2, 0, -2, 3, 0)))
    children = tuple((i % 3, (5 * i) % 9 - 4, i - 21, 1) for i in range(48))
    leaves = ((0, 2, 0, 0), (2, -1, 1, 2), (2, -1, 1, 2))
    expr = ("+", ("*", column(0, 1), column(1, 2)), ("-", column(2, 1), 4))
    for op in ("<", "<=", ">", ">="):
        edge = (0, 0, op, 1)
        check_case((parents, children, leaves), (edge, (1, 0, "==", 0)), expr, "threshold tree")
        check_case((parents, children), (edge,), 5, "threshold counts")
        repeated = ((3, 0, 1, 0), (-2, 0, -1, 0)) * 64
        check_case((repeated, children[:16]), (edge,),
                   ("*", column(0, 2), column(1, 2)), "threshold sample")
        for value in (-LIMIT, LIMIT):
            extreme = ((1, value, 1, 2),) * 48
            check_case((parents, extreme), (edge,), column(1, 2), "uniform eligibility")


def boundaries():
    signed = ((0, 1, -1, 0), (1, -1, 1, 0))
    for op in OPS:
        # The child values sum to zero but the individual key buckets do not.
        check_case((signed, signed), ((0, 0, op, 0),), ("*", column(0, 1), column(1, 1)), "signed")
    check_case((signed, signed[:1], signed[1:]), ((0, 0, "==", 0), (0, 0, "==", 0)), 17, "conflict")
    check_case((signed, signed, signed), ((0, 0, "*", 0), (0, 0, "<=", 0)),
               ("*", column(1, 1), column(2, 2)), "zero component")
    free = ((0, 0, "*", 0), (1, 0, "*", 0), (1, 1, "*", 1))
    shifted = ((0, 2, 5, 3), (1, -1, 0, 1))
    poly = ("*", column(0, 1), ("+", column(1, 1), column(3, 2)))
    check_case((shifted,) * 4, free, poly, "common independent factor")
    check_case((shifted,) * 4, free, column(2, 2), "column multiplicity")
    check_case((shifted,) * 4, free, ("-", poly, poly), "syntactic cancellation")

    expr = ("+", column(0, 1), column(0, 2))
    tables = tuple(((0, i + 1, 2, 0), (1, -3, i - 2, 1)) for i in range(6))
    for i in range(1, 6):
        expr = ("*", expr, ("+", column(i, 1), column(i, 2)))
    edges = tuple((i, 0, "<=" if i % 2 else "==", 0) for i in range(5))
    assert shape(expr)[2] == 64
    check_case(tables, edges, expr, "projection pressure")

    factors = [column(0, 2)] * 48
    while len(factors) > 1:
        factors = [("*", a, b) for a, b in zip(factors[::2], factors[1::2])] + (
            [factors[-1]] if len(factors) % 2 else [])
    assert shape(factors[0])[0] == 95
    check_case((((1, 2, -LIMIT, 0), (3, 4, 2, 0)),), (), factors[0], "degree 48")


def large():
    n = 16_384
    rows = ((LIMIT, -LIMIT, 0, 0), (-LIMIT, LIMIT, 0, 0)) * (n // 2)
    delta = ("-", column(0, 0), column(7, 0))
    expr = ("+", ("*", delta, delta), ("*", column(3, 0), column(3, 1)))
    free = tuple((i, 1, "*", 2) for i in range(7))
    # E[(X-Y)^2] = 2 M^2 for independent symmetric signs. The correlated
    # fields of the same row contribute -M^2 for every choice.
    result = solve((rows,) * 8, free, expr)
    assert type(result) is int and result == LIMIT ** 2 * n ** 8
    assert solve((rows,) * 8, free, -1) == -(n ** 8)

    copies = 128
    linked = tuple((i, i + 1, 0, 0) for i in range(8)) * copies
    edges = tuple((i, 0, "==", 0) for i in range(7))
    expr = ("+", ("*", column(0, 1), column(7, 1)),
            ("+", 3, ("-", column(7, 0), column(2, 0))))
    result = solve((linked,) * 8, edges, expr)
    assert type(result) is int and result == (204 + 8 * 3) * copies ** 8


def check():
    nonzero = 0
    for seed in range(1024):
        nonzero += check_case(*random_case(seed), seed) != 0
    assert nonzero > 300
    orientations()
    thresholds()
    boundaries()
    large()
    print("1024 random cases and all targeted and analytic checks passed")


if __name__ == "__main__":
    check()
