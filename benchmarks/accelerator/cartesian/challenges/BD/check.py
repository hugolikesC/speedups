"""Exhaustive arithmetic checks for the eight cancellation examples."""

import os
import sys
from itertools import product
from math import prod

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import cases


def shape(node, sources):
    if type(node) is int:
        assert -1_000_000 <= node <= 1_000_000
        return 1, 1, 1
    assert type(node) is tuple and len(node) == 3
    op, a, b = node
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < sources
        assert type(b) is int and 0 <= b < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    n, d, t = shape(a, sources)
    m, e, u = shape(b, sources)
    return n + m + 1, max(d, e) + 1, t * u if op == "*" else t + u


def validate(case):
    assert type(case) is tuple and len(case) == 3
    label, tables, expr = case
    assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
    assert 1 <= len(label) <= 32
    assert type(tables) is tuple and 1 <= len(tables) <= 8
    for table in tables:
        assert type(table) is tuple and len(table) <= 65_536
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    assert prod(max(1, len(table)) for table in tables) <= 4096
    nodes, depth, terms = shape(expr, len(tables))
    assert nodes <= 127 and depth <= 32 and terms <= 256
    if label == "limit":
        assert (nodes, depth, terms) == (127, 32, 256)


def evaluate(node, rows):
    if type(node) is int:
        return node
    op, left, right = node
    if op == "col":
        return rows[left][right]
    x = evaluate(left, rows)
    y = evaluate(right, rows)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    return x * y


def reduced(label, rows):
    x, b, _, _ = rows[0]
    if label in ("commute", "aligned", "limit"):
        return 0
    if label == "distributed":
        return rows[1][1]
    if label == "signs":
        return -x * b
    if label == "residue":
        return x**4
    if label == "shifted":
        return {-2: 0, 0: 8, 4: 24}[x]
    assert label == "marginals"
    t = rows[1][0]
    return x * (x - t) * (x + t + 2)


def check():
    expected = {
        "commute": 0, "distributed": 120, "signs": -16, "residue": 2 * 10**24,
        "aligned": 0, "shifted": 32, "marginals": 24, "limit": 0,
    }
    batch = tuple(cases())
    assert len(batch) == 8 and batch == tuple(cases())
    for case in batch:
        validate(case)
        label, tables, expr = case
        total = 0
        for rows in product(*tables):
            value = evaluate(expr, rows)
            assert value == reduced(label, rows), (label, rows, value)
            total += value
        assert total == expected[label], (label, total)
    assert {case[0] for case in batch} == set(expected)
    data = {name: (tables, expr) for name, tables, expr in batch}
    (a,), first = data["aligned"]
    (b,), second = data["shifted"]
    assert first == second and a != b
    assert all(sorted(x) == sorted(y) for x, y in zip(zip(*a), zip(*b)))
    for name, side in (("shifted", 1), ("marginals", 2)):
        tables, expr = data[name]
        diffs = tuple(evaluate(expr[side], rows) for rows in product(*tables))
        assert any(diffs) and sum(diffs) == 0


if __name__ == "__main__":
    check()
    print("All eight cases passed")
