"""Differential checks against literal enumeration of small row products."""

from itertools import product
from math import prod
import operator
import os
from random import Random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tiny import solve


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, left, right = expr
    if op == "col":
        return rows[left][right]
    x = evaluate(left, rows)
    y = evaluate(right, rows)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def verify(tables, edges, expr, hand=None):
    tests = {"==": operator.eq, "!=": operator.ne, "<": operator.lt,
             "<=": operator.le, ">": operator.gt, ">=": operator.ge,
             "*": lambda a, b: True}
    assert 1 <= len(tables) <= 8 and len(edges) == len(tables) - 1
    assert prod(max(1, len(t)) for t in tables) <= 4096
    assert all(len(t) <= 128 for t in tables)
    expected = 0
    for rows in product(*tables):
        if all(tests[op](rows[p][a], rows[i][b])
               for i, (p, a, op, b) in enumerate(edges, 1)):
            expected += evaluate(expr, rows)
    if hand is not None:
        assert expected == hand
    actual = solve(tables, edges, expr)
    assert type(actual) is int and actual == expected, (tables, edges, expr, actual, expected)


def orientations():
    # A key of 1 against keys 0, 1, 1, 2 with weights 5, 4, -1, -7.
    answers = {"==": 3, "!=": -2, "<": -7, "<=": -4, ">": 5, ">=": 8, "*": 1}
    reverse = {"==": "==", "!=": "!=", "<": ">", "<=": ">=",
               ">": "<", ">=": "<=", "*": "*"}
    for a, b in product(range(4), repeat=2):
        anchor = tuple(1 if j == a else 13 for j in range(4))
        options = tuple(tuple(key if j == b else value for j in range(4))
                        for key, value in ((0, 5), (1, 4), (1, -1), (2, -7)))
        for op, answer in answers.items():
            edge = ((0, a, op, b),)
            value = ("col", 1, (b + 1) % 4)
            verify(((anchor,), options), edge, value, answer)
            verify(((anchor, anchor), options), edge, value, 2 * answer)
            verify((options, (anchor,)), ((0, b, op, a),),
                   ("col", 0, (b + 1) % 4), answers[reverse[op]])
            for option in options:
                verify(((anchor,), (option,)), edge, value)


def examples():
    rows = ((1, 4, -3, 2), (2, -1, 0, 4), (1, 4, -3, 2))
    x, y, z = ("col", 0, 1), ("col", 1, 2), ("col", 2, 3)
    verify((rows,), (), x, 7)
    verify((rows,), (), ("*", x, x), 33)
    verify((rows,), (), ("-", -5, 3), -24)
    verify(((),), (), 4, 0)
    verify((rows, (), rows), ((0, 0, "*", 0), (1, 3, "!=", 3)), z, 0)
    verify((rows, rows), ((0, 1, "<", 2),), 0, 0)
    verify((rows, rows), ((0, 3, "==", 2),), ("+", x, y), 0)

    # A later fixed filter shrinks the child of a still-pending join.
    fixed = ((2, 5, 7, 8),)
    verify((rows, rows, fixed), ((0, 0, "<", 0), (1, 0, "==", 0)),
           ("*", ("-", x, y), z), 64)
    # Conversely it can shrink a parent after an earlier edge was retained.
    verify((rows, rows, fixed), ((0, 0, ">", 0), (0, 0, "==", 0)),
           ("-", ("*", x, z), y), -10)
    free = tuple((0, 0, "*", 3) for _ in range(4))
    tables = (rows, fixed, rows, rows[:2], rows)
    verify(tables, free, ("*", ("-", y, x), ("+", z, x)))
    verify(tables, free, ("-", ("*", z, x), ("*", x, z)), 0)
    verify(tables, free, ("+", y, -3), 216)
    verify(tables, free, -7, -378)
    for op in ("+", "-", "*"):
        verify(tables, free, (op, x, z))
        verify(tables, free, (op, y, x))
        verify(tables, free, (op, x, ("col", 0, 2)))
    # The first root row has no fifth-table match. Later rows select
    # different allowed sets while an unrelated sibling loop intervenes.
    prefix = ((0, 1, 1, 0), (1, 3, 0, 0), (2, 5, 4, 0), (1, -2, -2, 0))
    links = ((0, 0, "*", 0), (0, 0, "<=", 0), (1, 0, "==", 0),
             (0, 0, "==", 0))
    verify((prefix, rows, rows, rows, rows), links,
           ("*", ("-", x, z), ("+", ("col", 3, 1), ("col", 4, 1))))

    # Limit cases for table size, Cartesian size, arithmetic and depth.
    wide = tuple((i % 8, i - 64, i, 3) for i in range(128))
    small = tuple((i % 8, 2, 3 - i, i % 3) for i in range(32))
    verify((wide, small), ((0, 0, "==", 0),), -1, -512)
    verify((wide, small), ((0, 0, "*", 0),), ("*", x, y))
    verify((small, wide), ((0, 0, "<=", 0),), ("+", x, ("*", x, y)))
    big = ((0, -1_000_000, 0, 0), (0, 1_000_000, 0, 0))
    powers = [x]
    for _ in range(5):
        powers.append(("*", powers[-1], powers[-1]))
    verify((big,), (), ("*", powers[5], powers[4]), 2 * 1_000_000**48)
    nested = x
    for i in range(31):
        nested = ("-", i - 16, nested)
    verify((rows,), (), nested)
    expanded = 1
    for i in range(6):
        expanded = ("*", expanded, ("+", ("col", i, 0), ("col", 7 - i, 2)))
    edges = ((0, 0, "==", 0), (0, 2, "<=", 2), (1, 3, "*", 1),
             (1, 1, "!=", 1), (0, 3, ">=", 3), (2, 1, "*", 0), (3, 2, "<", 3))
    verify((rows[:2],) * 8, edges, expanded)


def random_case(seed):
    rng = Random(104729 + seed)
    n = rng.randint(1, 8)
    limits = (-1_000_000, -4, -2, -1, 0, 0, 1, 2, 5, 1_000_000)
    operators = ("==", "!=", "<", "<=", ">", ">=", "*")
    forced = {"==": 0, "!=": -1, "<": 1, "<=": 0, ">": -1, ">=": 0, "*": 0}
    tables, edges, anchors = [], [], []
    empty = rng.randrange(n) if seed % 23 == 0 else -1
    for i in range(n):
        first = [rng.randint(-3, 3) for _ in range(4)]
        if i:
            p = rng.randrange(i)
            a, b = rng.randrange(4), rng.randrange(4)
            op = "*" if seed % 6 == 0 else rng.choice(operators)
            edges.append((p, a, op, b))
            if op != "*":
                first[b] = anchors[p][a] + forced[op]
        anchors.append(tuple(first))
        count = rng.randint(1, 4 if n <= 5 else 2)
        table = [] if seed % 3 == 0 else [tuple(first)]
        while len(table) < count:
            if table and rng.randrange(4) == 0:
                table.append(rng.choice(table))
            else:
                table.append(tuple(rng.choice(limits) for _ in range(4)))
        rng.shuffle(table)
        tables.append(() if i == empty else tuple(table))

    def expression(depth):
        if not depth or rng.randrange(6) == 0:
            if rng.randrange(4) == 0:
                return rng.choice(limits)
            return ("col", rng.randrange(n), rng.randrange(4))
        left = expression(depth - 1)
        right = left if rng.randrange(4) == 0 else expression(depth - 1)
        return (rng.choice(("+", "-", "*")), left, right)

    expr = expression(3)
    if seed % 11 == 0:
        expr = ("-", expr, expr)
    elif seed % 11 == 1:
        expr = rng.choice(limits)
    elif seed % 11 == 2:
        expr = ("col", rng.randrange(n), rng.randrange(4))
    verify(tuple(tables), tuple(edges), expr)


if __name__ == "__main__":
    orientations()
    examples()
    for seed in range(1536):
        random_case(seed)
    print("All orientations, hand cases and 1536 seeded trees passed")
