"""Validate the fixtures and evaluate only their bounded Cartesian products."""

import sys
from itertools import product
from math import prod
from operator import eq, ge, gt, le, lt, ne
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


OPS = {"==": eq, "!=": ne, "<": lt, "<=": le, ">": gt, ">=": ge,
       "*": lambda a, b: True}


def shape(node, width):
    if type(node) is int:
        assert abs(node) <= 1000000
        return 1, 1, 1
    assert type(node) is tuple and len(node) == 3
    op, x, y = node
    assert type(op) is str
    if op == "col":
        assert type(x) is int and 0 <= x < width
        assert type(y) is int and 0 <= y < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    a, da, ta = shape(x, width)
    b, db, tb = shape(y, width)
    return a + b + 1, max(da, db) + 1, ta * tb if op == "*" else ta + tb


def validate(case):
    assert type(case) is tuple and len(case) == 5
    label, tables, edges, group, expr = case
    assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
    assert 1 <= len(label) <= 32
    assert type(tables) is tuple and 1 <= len(tables) <= 8
    assert type(edges) is tuple and len(edges) + 1 == len(tables)
    assert type(group) is int and 0 <= group < 4
    for table in tables:
        assert type(table) is tuple and len(table) <= 16384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and abs(v) <= 1000000 for v in row)
    size = prod(max(1, len(t)) for t in tables)
    assert size <= 4096
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert type(p) is int and 0 <= p < child
        assert type(a) is int and 0 <= a < 4
        assert type(b) is int and 0 <= b < 4
        assert type(op) is str and op in OPS
    nodes, depth, terms = shape(expr, len(tables))
    assert nodes <= 95 and depth <= 32 and terms <= 64
    if label == "deep":
        assert (nodes, depth, terms) == (95, 32, 1)
    if label == "determinants":
        assert terms == 64
    if label == "branching":
        assert size == 4096


def interpret(node, rows):
    if type(node) is int:
        return node
    op, x, y = node
    if op == "col":
        return rows[x][y]
    a, b = interpret(x, rows), interpret(y, rows)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    return a * b


def direct(tables, edges, group, expr):
    counts = {}
    totals = {}
    for rows in product(*tables):
        if all(OPS[op](rows[p][a], rows[i][b]) for i, (p, a, op, b) in enumerate(edges, 1)):
            label = rows[0][group]
            counts[label] = counts.get(label, 0) + 1
            totals[label] = totals.get(label, 0) + interpret(expr, rows)
    return tuple((k, counts[k], totals[k]) for k in sorted(counts))


def main():
    m = 10**6
    expected = {
        "threshold": ((-65536, 1, -(2**64)), (-32768, 1, -(2**63)),
                      (32768, 1, 2**63), (65536, 1, 2**64)),
        "deep": ((-9, 1, (m - 1)**48), (9, 2, 2 * 10**288)),
        "residual": ((-5, 3, -11), (5, 2, 0)),
        "twosides": ((-1, 6, 0), (4, 6, 500000**9 * (1 - m**7)),
                     (9, 4, 500000**9 + 512)),
        "exclude": ((-1, 2, m**5 - m**12), (0, 2, m**5 + m**12),
                    (1, 2, 0), (2, 3, m**5)),
        "withinrow": ((2, 8, -8 * 10**72),),
        "determinants": ((m - 2, 1024, -1024), (m - 1, 1024, 1024),
                         (m, 1024, 2048 * 10**12)),
        "branching": ((7, 4096, -4096 * prod(range(m - 7, m + 1))**5),),
    }
    batch = tuple(cases())
    assert len(batch) == 8 and batch == tuple(cases())
    for case in batch:
        validate(case)
        actual = direct(*case[1:])
        assert actual == expected.pop(case[0]), (case[0], actual)
    assert not expected
    assert {edge[2] for case in batch for edge in case[2]} == set(OPS)
    print("All eight exact totals and counts verified.")


if __name__ == "__main__":
    main()
