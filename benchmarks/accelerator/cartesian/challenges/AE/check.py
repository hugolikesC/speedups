"""Enumerate bounded combinations and compare with hand-derived results."""

import sys
from itertools import product
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def shape(node, size):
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
    n, d, t = shape(a, size)
    m, e, u = shape(b, size)
    return n + m + 1, max(d, e) + 1, t * u if op == "*" else t + u


def value(node, selection):
    if type(node) is int:
        return node
    op, a, b = node
    if op == "col":
        return selection[a][b]
    x = value(a, selection)
    y = value(b, selection)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def check():
    expected = {
        "selective": 6,
        "replicated": 210,
        "constant": -4_096_000_000,
        "aliases": 6 * 9,
        "projection": 3 * 15 - 10,
        "zerorows": 4 * 9 + 4 * 9 - 3 * 4,
        "binomial": 7 * 256,
        "extreme": 1 - 10 ** 384,
    }
    batch = tuple(cases())
    assert len(batch) == 8 and batch == tuple(cases())
    results = {}
    for item in batch:
        assert type(item) is tuple and len(item) == 3
        label, tables, expr = item
        assert type(label) is str and label.isascii() and label.isalpha()
        assert label.islower() and len(label) <= 20 and label not in results
        assert type(tables) is tuple and 1 <= len(tables) <= 8
        for table in tables:
            assert type(table) is tuple and len(table) <= 65_536
            for row in table:
                assert type(row) is tuple and len(row) == 4
                assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
        assert prod(max(1, len(table)) for table in tables) <= 4096
        nodes, depth, terms = shape(expr, len(tables))
        assert nodes <= 127 and depth <= 32 and terms <= 256
        if label == "extreme":
            assert nodes == 127
        if label == "binomial":
            assert terms == 256
        answer = sum(value(expr, rows) for rows in product(*tables))
        assert type(answer) is int and answer == expected[label], (label, answer)
        results[label] = answer
        # Each case must expose a wrong implementation that discards repeats.
        unique = tuple(tuple(dict.fromkeys(table)) for table in tables)
        assert answer != sum(value(expr, rows) for rows in product(*unique)), label
    assert results == expected
    assert results["replicated"] == 5 * 7 * results["selective"]


if __name__ == "__main__":
    check()
    print("All eight multiset cases passed and all eight detected lost duplicates.")
