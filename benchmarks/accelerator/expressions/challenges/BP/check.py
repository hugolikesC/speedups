"""Enumerate the challenge inputs and compare with hand-derived answers."""

import os
import re
import sys
from itertools import product
from math import prod
from operator import eq, ge, gt, le, lt, ne

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import cases


TESTS = {"<": lt, "<=": le, "==": eq, "!=": ne, ">=": ge, ">": gt,
         "*": lambda x, y: True}


def measure(node, size):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 1
    assert type(node) is tuple and len(node) == 3
    op, a, b = node
    assert type(op) is str
    if op == "col":
        assert type(a) is type(b) is int and 0 <= a < size and 0 <= b < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    na, da, wa = measure(a, size)
    nb, db, wb = measure(b, size)
    return na + nb + 1, max(da, db) + 1, wa * wb if op == "*" else wa + wb


def validate(name, tables, edges, group, expr):
    assert type(name) is str and re.fullmatch("[a-z]+", name)
    assert type(tables) is tuple and 1 <= len(tables) <= 8
    assert prod(max(1, len(t)) for t in tables) <= 4096
    for t in tables:
        assert type(t) is tuple and len(t) <= 16384
        for row in t:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for i, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert all(type(k) is int for k in (p, a, b))
        assert 0 <= p < i and 0 <= a < 4 and 0 <= b < 4
        assert type(op) is str and op in TESTS
    assert type(group) is int and 0 <= group < 4
    nodes, depth, width = measure(expr, len(tables))
    assert nodes <= 95 and depth <= 32 and width == 64
    if name == "deep":
        assert nodes == 95 and depth == 32


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, left, right = expr
    if op == "col":
        return rows[left][right]
    a = evaluate(left, rows)
    b = evaluate(right, rows)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    return a * b


def brute(tables, edges, group, expr):
    matches = {}
    for rows in product(*tables):
        if all(TESTS[op](rows[parent][a], rows[i][b])
               for i, (parent, a, op, b) in enumerate(edges, 1)):
            matches.setdefault(rows[0][group], []).append(evaluate(expr, rows))
    return tuple((key, len(xs), sum(xs)) for key, xs in sorted(matches.items()))


def check():
    expected = {
        "deep": ((-5, 2, 2**37), (0, 1, 64 * 3**36), (9, 1, 0)),
        "permuted": ((-2, 1, 0), (4, 8, 0)),
        "threshold": ((-8, 2 * 3**6, 2), (8, 2 * 2**6, 0)),
        "square": ((-6, 2, 1), (-5, 3, 3), (-4, 3, 4)),
        "conjugate": ((-4, 3, 7 * 1_999_999**2), (2, 2, 0), (5, 2, 0)),
        "telescope": ((-5, 4, 2), (4, 2, 6)),
        "unit": ((-1, 3, 31), (9, 1, 32)),
        "constant": ((-4, 2, -2), (7, 21, -21)),
    }
    suite = tuple(cases())
    assert len(suite) == 8 and suite == tuple(cases())
    seen, operators = set(), set()
    for case in suite:
        assert type(case) is tuple and len(case) == 5
        validate(*case)
        label, tables, edges, group, expr = case
        assert label not in seen
        seen.add(label)
        operators.update(edge[2] for edge in edges)
        result = brute(tables, edges, group, expr)
        assert result == expected[label], (label, result, expected[label])
    assert seen == expected.keys() and operators == TESTS.keys()


if __name__ == "__main__":
    check()
    print("All eight 64-term cases passed structural and exhaustive checks.")
