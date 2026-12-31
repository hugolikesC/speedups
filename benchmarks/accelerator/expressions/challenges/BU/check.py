"""Validate the eight inputs and compare direct enumeration to hand answers."""

import sys
from itertools import product
from math import prod
from operator import eq, ge, gt, le, lt, ne
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


OPS = {"==": eq, "!=": ne, "<": lt, ">": gt, "<=": le, ">=": ge, "*": None}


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
    assert op in ("+", "-", "*")
    na, da, ta = shape(a, n)
    nb, db, tb = shape(b, n)
    return 1 + na + nb, 1 + max(da, db), ta * tb if op == "*" else ta + tb


def validate(case):
    assert type(case) is tuple and len(case) == 5
    label, tables, edges, group, expr = case
    assert type(label) is str and label.isascii() and label.isalpha()
    assert label.islower() and len(label) <= 16
    assert type(tables) is tuple and 1 <= len(tables) <= 8
    for table in tables:
        assert type(table) is tuple and len(table) <= 16_384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
    assert prod(max(1, len(t)) for t in tables) <= 4096
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        parent, a, op, b = edge
        assert type(parent) is int and 0 <= parent < child
        assert type(a) is type(b) is int and 0 <= a < 4 and 0 <= b < 4
        assert type(op) is str and op in OPS
    assert type(group) is int and 0 <= group < 4
    nodes, depth, terms = shape(expr, len(tables))
    assert nodes <= 95 and depth <= 32 and terms <= 64


def value(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    x, y = value(a, rows), value(b, rows)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    return x * y


def enumerate_answers(tables, edges, group, expr):
    totals = {}
    for rows in product(*tables):
        for child, (parent, a, op, b) in enumerate(edges, 1):
            if op != "*" and not OPS[op](rows[parent][a], rows[child][b]):
                break
        else:
            label = rows[0][group]
            count, total = totals.get(label, (0, 0))
            totals[label] = count + 1, total + value(expr, rows)
    return tuple((k, *totals[k]) for k in sorted(totals))


def main():
    lo = -1_000_000
    expected = {
        "below": ((lo + 1, 4, 0), (lo + 2, 3, 5)),
        "through": ((lo, 2, 0), (lo + 1, 6, 10), (lo + 2, 4, 12)),
        "above": ((lo, 5, 4_000_001), (lo + 1, 3, 3_999_996),
                  (-1, 2, 1_000_002), (0, 1, 1_000_000)),
        "onward": ((lo, 6, 4_000_001), (lo + 1, 5, 3_999_996),
                   (-1, 3, 1_000_002), (0, 2, 1_000_000), (1_000_000, 1, 0)),
        "interior": ((-4, 3, -33), (-3, 2, 14)),
        "fork": ((-8, 18, 69), (7, 24, 99)),
        "exclude": ((lo, 3, 6), (lo + 1, 4, -6), (lo + 2, 5, 0),
                    (-1, 4, 7), (1_000_000, 4, -7)),
        "none": (),
    }
    inputs = tuple(cases())
    assert len(inputs) == 8 and inputs == tuple(cases())
    operators = set()
    for item in inputs:
        validate(item)
        label, tables, edges, group, expr = item
        operators.update(e[2] for e in edges)
        assert label in expected
        answer = enumerate_answers(tables, edges, group, expr)
        assert answer == expected.pop(label), (label, answer)
    assert not expected and operators == set(OPS)


if __name__ == "__main__":
    main()
