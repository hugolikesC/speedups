"""Validate the case contract and check hand counts against exhaustive choices."""

import os
import re
import sys
from itertools import product
from math import prod
from operator import add, eq, ge, gt, le, lt, mul, ne, sub

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import cases

TESTS = {"==": eq, "<": lt, "<=": le, ">": gt, ">=": ge, "!=": ne}
ARITHMETIC = {"+": add, "-": sub, "*": mul}


def shape(expr, n):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < n
        assert type(b) is int and 0 <= b < 4
        return 1, 1, 1
    assert op in ARITHMETIC
    an, ad, at = shape(a, n)
    bn, bd, bt = shape(b, n)
    return an + bn + 1, max(ad, bd) + 1, at * bt if op == "*" else at + bt


def validate(tables, edges, group, expr):
    assert type(tables) is tuple and 1 <= len(tables) <= 8
    for table in tables:
        assert type(table) is tuple and len(table) <= 16384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
    assert prod(max(1, len(table)) for table in tables) <= 4096
    assert type(group) is int and 0 <= group < 4
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for i, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert all(type(v) is int for v in (p, a, b))
        assert 0 <= p < i and 0 <= a < 4 and 0 <= b < 4
        assert type(op) is str and (op in TESTS or op == "*")
    nodes, depth, terms = shape(expr, len(tables))
    assert nodes <= 95 and depth <= 32 and terms <= 64


def evaluate(expr, selection):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return selection[a][b]
    return ARITHMETIC[op](evaluate(a, selection), evaluate(b, selection))


def brute(tables, edges, group, expr):
    groups = {}
    for rows in product(*tables):
        for i, (p, a, op, b) in enumerate(edges, 1):
            if op != "*" and not TESTS[op](rows[p][a], rows[i][b]):
                break
        else:
            groups.setdefault(rows[0][group], []).append(evaluate(expr, rows))
    return tuple((k, len(v), sum(v)) for k, v in sorted(groups.items()))


def check():
    expected = {
        "echoes": ((-6, 4, 96), (1, 1, 12)),
        "fanout": ((-5, 24, -96), (10, 6, 0)),
        "upper": ((-1, 36, -78), (2, 3, 10)),
        "lower": ((-1, 6, 30), (10, 42, 204)),
        "exclusion": ((-3, 9, -36), (4, 2, 12), (9, 10, 0)),
        "independent": ((-7, 2560, -28160), (7, 1536, -16896)),
        "routing": ((-5, 16, 32), (3, 6, 78)),
        "selfpairs": ((-7, 25, 12 * 2_000_000**4), (10, 4, 0)),
    }
    batch = tuple(cases())
    assert len(batch) == 8 and batch == tuple(cases())
    labels, observed = set(), set()
    for case in batch:
        assert type(case) is tuple and len(case) == 5
        label, tables, edges, group, expr = case
        assert type(label) is str and re.fullmatch(r"[a-z]{1,20}", label)
        assert label not in labels
        labels.add(label)
        validate(tables, edges, group, expr)
        observed.update(e[2] for e in edges)
        actual = brute(tables, edges, group, expr)
        assert actual == expected[label], (label, actual)
        distinct = tuple(tuple(dict.fromkeys(t)) for t in tables)
        reduced = brute(distinct, edges, group, expr)
        assert sum(c for _, c, _ in reduced) < sum(c for _, c, _ in actual)
    assert labels == set(expected) and observed == set(TESTS) | {"*"}


if __name__ == "__main__":
    check()
