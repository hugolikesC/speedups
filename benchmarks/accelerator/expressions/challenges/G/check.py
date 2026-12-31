"""Validate the complete input contract and compare against direct enumeration."""

import re
import sys
from itertools import product
from math import prod
from operator import eq, ge, gt, le, lt, ne
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


OPS = {"==": eq, "!=": ne, "<": lt, "<=": le, ">": gt, ">=": ge,
       "*": lambda x, y: True}

EXPECTED = {
    "less": ((-10, 5, 18), (-8, 4, 36), (3, 1, -1)),
    "atmost": ((-10, 6, 21), (-8, 8, 72), (3, 2, 4), (9, 1, 1)),
    "greater": ((-6, 2, 0), (2, 4, -10), (5, 5, 24)),
    "atleast": ((-11, 2, 0), (-6, 4, 20), (2, 4, -10), (5, 6, 33)),
    "exclude": ((-7, 4, 51), (-1, 2, 61), (2, 3, 37)),
    "fork": ((-9, 9, -64), (-2, 9, 4)),
    "chain": ((-8, 5, 68), (-1, 5, 68), (2, 1, 16)),
    "independent": ((-1_000_000, 14, 0), (0, 7, -40)),
}


def field(x):
    return type(x) is int and 0 <= x < 4


def shape(expr, n):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < n and field(b)
        return 1, 1, 1
    assert op in ("+", "-", "*")
    na, da, ta = shape(a, n)
    nb, db, tb = shape(b, n)
    return 1 + na + nb, 1 + max(da, db), ta * tb if op == "*" else ta + tb


def validate(tables, edges, group, expr):
    assert type(tables) is tuple and 1 <= len(tables) <= 8
    for table in tables:
        assert type(table) is tuple and 0 <= len(table) <= 16384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
    assert prod(max(1, len(t)) for t in tables) <= 4096
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert type(p) is int and 0 <= p < child
        assert field(a) and field(b) and type(op) is str and op in OPS
    assert field(group)
    nodes, depth, terms = shape(expr, len(tables))
    assert nodes <= 95 and depth <= 32 and terms <= 64


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    x, y = evaluate(a, rows), evaluate(b, rows)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    return x * y


def exhaustive(tables, edges, group, expr):
    contributions = {}
    for rows in product(*tables):
        if all(OPS[op](rows[p][a], rows[i][b])
               for i, (p, a, op, b) in enumerate(edges, 1)):
            key = rows[0][group]
            contributions.setdefault(key, []).append(evaluate(expr, rows))
    return tuple((key, len(values), sum(values))
                 for key, values in sorted(contributions.items()))


def main():
    batch = tuple(cases())
    assert len(batch) == 8 and batch == tuple(cases())
    names, operators = set(), set()
    for case in batch:
        assert type(case) is tuple and len(case) == 5
        name, tables, edges, group, expr = case
        assert type(name) is str and re.fullmatch("[a-z]{1,24}", name)
        assert name not in names
        names.add(name)
        validate(tables, edges, group, expr)
        operators.update(edge[2] for edge in edges)
        actual = exhaustive(tables, edges, group, expr)
        assert actual == EXPECTED[name], (name, actual, EXPECTED[name])
    assert names == set(EXPECTED) and operators == set(OPS)
    print("Passed eight bounded exhaustive cases covering all seven edge types.")


if __name__ == "__main__":
    main()
