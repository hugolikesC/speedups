"""Validate input limits and evaluate each formula on all physical choices."""

import os
import sys
from itertools import product
from math import prod

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import cases


def shape(node, tables):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 1
    assert type(node) is tuple and len(node) == 3
    op, x, y = node
    assert type(op) is str
    if op == "col":
        assert type(x) is int and 0 <= x < len(tables)
        assert type(y) is int and 0 <= y < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    nx, dx, tx = shape(x, tables)
    ny, dy, ty = shape(y, tables)
    return 1 + nx + ny, 1 + max(dx, dy), tx * ty if op == "*" else tx + ty


def evaluate(node, rows):
    if type(node) is int:
        return node
    op, a, b = node
    if op == "col":
        return rows[a][b]
    left, right = evaluate(a, rows), evaluate(b, rows)
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    assert op == "*"
    return left * right


def check():
    expected = {
        "layout": -48,
        "renamed": -48,
        "fields": -232,
        "sources": 48,
        "powers": 2,
        "aliases": 100,
        "transpose": 16_000_000_000_000_000_000,
        "cycle": 165_150_720,
    }
    batch = tuple(cases())
    assert len(batch) == 8 and batch == tuple(cases())
    inputs = {}
    for case in batch:
        assert type(case) is tuple and len(case) == 3
        label, tables, expr = case
        assert type(label) is str and label.isascii() and label.isalpha()
        assert label.islower() and label not in inputs
        assert type(tables) is tuple and 1 <= len(tables) <= 8
        for table in tables:
            assert type(table) is tuple and len(table) <= 65536
            for row in table:
                assert type(row) is tuple and len(row) == 4
                assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
        choices = prod(max(1, len(t)) for t in tables)
        nodes, depth, terms = shape(expr, tables)
        assert choices <= 4096 and nodes <= 127 and depth <= 32 and terms <= 256
        if label == "cycle":
            assert (choices, terms) == (4096, 256)
        result = sum(evaluate(expr, rows) for rows in product(*tables))
        assert result == expected[label], (label, result, expected[label])
        inputs[label] = tables, expr
    assert inputs.keys() == expected.keys()

    # Check invariance for every corresponding choice, including duplicates.
    original, a = inputs["layout"]
    moved, b = inputs["renamed"]
    unchanged, c = inputs["fields"]
    assert unchanged == original
    assert tuple(map(len, moved)) == (4, 2, 3)
    for i, j, k in product(range(2), range(3), range(4)):
        before = (original[0][i], original[1][j], original[2][k])
        after = (moved[0][k], moved[1][i], moved[2][j])
        assert evaluate(a, before) == evaluate(b, after)
        x, y, z, w = before[0]
        swapped = ((y, x, z, w), before[1], before[2])
        assert evaluate(a, swapped) == evaluate(c, before)
    (first, second), _ = inputs["sources"]
    assert all(sorted(x) == sorted(y) for x, y in zip(zip(*first), zip(*second)))
    alias, _ = inputs["aliases"]
    assert alias[0] is alias[1]


if __name__ == "__main__":
    check()
    print("All eight cases passed the exhaustive and permutation checks")
