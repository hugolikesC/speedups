"""Enumerate the tiny cases and compare with independently derived totals."""

import os
import re
import sys
from itertools import product
from math import prod

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import cases


def inspect_tree(expr, sources):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < 8
        assert type(b) is int and 0 <= b < 4
        sources.add(a)
        return 1, 1, 1
    assert op in ("+", "-", "*")
    na, da, wa = inspect_tree(a, sources)
    nb, db, wb = inspect_tree(b, sources)
    return na + nb + 1, max(da, db) + 1, wa * wb if op == "*" else wa + wb


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, left, right = expr
    if op == "col":
        return rows[left][right]
    x, y = evaluate(left, rows), evaluate(right, rows)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    return x * y


def check():
    expected = {
        "unequal": 576 * 14,
        "copies": 4096 * (-85),
        "balance": 192 * (9 - 3),
        "vanishing": 384 * (7 + 2),
        "allfields": 256 * sum(range(1, 9)),
        "diagonal": 256 * 8 * 1_000_000**3,
        # The factors are 2S + 8 and 2S + 16 for a sum S of signed magnitudes.
        "full": 256 * (4 * sum(i * i for i in range(1, 9)) + 8 * 16),
        "empty": 0,
    }
    suite = tuple(cases())
    assert len(suite) == 8 and suite == tuple(cases())
    seen = set()
    for case in suite:
        assert type(case) is tuple and len(case) == 3
        label, tables, expr = case
        assert type(label) is str and re.fullmatch("[a-z]+", label)
        assert label not in seen and label in expected
        seen.add(label)
        assert type(tables) is tuple and len(tables) == 8
        assert prod(max(1, len(table)) for table in tables) <= 4096
        for table in tables:
            assert type(table) is tuple and len(table) <= 65536
            for row in table:
                assert type(row) is tuple and len(row) == 4
                assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
        sources = set()
        nodes, depth, terms = inspect_tree(expr, sources)
        assert sources == set(range(8))
        assert nodes <= 127 and depth <= 32 and terms <= 256
        if label == "allfields":
            assert depth == 32
        if label == "full":
            assert terms == 256
        result = sum(evaluate(expr, rows) for rows in product(*tables))
        assert result == expected[label], (label, result)
    assert seen == expected.keys()


if __name__ == "__main__":
    check()
    print("All eight cases passed direct enumeration and structural checks.")
