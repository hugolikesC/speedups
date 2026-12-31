"""Validate every occurrence in the syntax trees and enumerate tiny products."""

import os
import re
import sys
from itertools import product
from math import prod

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import cases


def shape(node, n):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 1
    assert type(node) is tuple and len(node) == 3
    op, a, b = node
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < n
        assert type(b) is int and 0 <= b < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    na, da, ta = shape(a, n)
    nb, db, tb = shape(b, n)
    return na + nb + 1, 1 + max(da, db), ta * tb if op == "*" else ta + tb


def evaluate(node, rows):
    if type(node) is int:
        return node
    op, a, b = node
    if op == "col":
        return rows[a][b]
    left = evaluate(a, rows)
    right = evaluate(b, rows)
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    return left * right


def check():
    expected = {
        "even": 3 * 2**32,
        "odd": -(3**32),
        "maximum": 128 * (10**384 + 999999**64),
        "independent": 3 * (2**31 - 3**31),
        "paired": 4**30,
        "binomial": 2**39,
        "constant": 2 * (4 - 3 * 10**186),
        "neighbors": 10 * 3**29,
    }
    batch = tuple(cases())
    assert len(batch) == 8 and batch == tuple(cases())
    labels = set()
    for case in batch:
        assert type(case) is tuple and len(case) == 3
        label, tables, expr = case
        assert type(label) is str and re.fullmatch(r"[a-z]{1,24}", label)
        assert label not in labels
        labels.add(label)
        assert type(tables) is tuple and 1 <= len(tables) <= 8
        for table in tables:
            assert type(table) is tuple and len(table) <= 65536
            for row in table:
                assert type(row) is tuple and len(row) == 4
                assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
        assert prod(max(1, len(table)) for table in tables) <= 4096
        nodes, depth, terms = shape(expr, len(tables))
        assert 1 <= nodes <= 127 and depth == 32 and 1 <= terms <= 256
        if label == "maximum":
            assert nodes == 127
        if label == "binomial":
            assert terms == 256
        answer = sum(evaluate(expr, rows) for rows in product(*tables))
        assert answer == expected[label], (label, answer)
    assert labels == set(expected)


if __name__ == "__main__":
    check()
