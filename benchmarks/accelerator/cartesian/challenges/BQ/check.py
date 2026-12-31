"""Validate the language and enumerate all physical row combinations."""

import re
import sys
from itertools import product
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def shape(expr, table_count):
    # Count every occurrence, including repeated copies of a subtree.
    if type(expr) is int:
        assert -1_000_000 <= expr <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < table_count
        assert type(b) is int and 0 <= b < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    na, da, ta = shape(a, table_count)
    nb, db, tb = shape(b, table_count)
    terms = ta * tb if op == "*" else ta + tb
    return na + nb + 1, max(da, db) + 1, terms


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    left, right = evaluate(a, rows), evaluate(b, rows)
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    return left * right


def check():
    expected = {
        "odd_gap": 1,
        "even_swap": -1,
        "unit_determinant": 3,
        "mixed_powers": -1,
        "unequal_masses": -12,
        "eight_sources": -1,
        "literal_offset": 3,
        "high_low": 10**384 + 1,
    }
    tests = tuple(cases())
    assert len(tests) == 8 and tests == tuple(cases())
    seen = set()
    sizes = []
    for case in tests:
        assert type(case) is tuple and len(case) == 3
        name, tables, expr = case
        assert type(name) is str and re.fullmatch(r"[a-z][a-z0-9_]{1,40}", name)
        assert name not in seen
        seen.add(name)
        assert type(tables) is tuple and 1 <= len(tables) <= 8
        for table in tables:
            assert type(table) is tuple and len(table) <= 65_536
            for row in table:
                assert type(row) is tuple and len(row) == 4
                assert all(type(v) is int and -1_000_000 <= v <= 1_000_000 for v in row)
        assert prod(max(1, len(table)) for table in tables) <= 4096
        sizes.append(shape(expr, len(tables)))
        nodes, depth, terms = sizes[-1]
        assert nodes <= 127 and depth <= 32 and terms <= 256
        result = sum(evaluate(expr, rows) for rows in product(*tables))
        assert result == expected[name], (name, result)
    assert seen == expected.keys()
    assert tuple(map(max, zip(*sizes))) == (127, 32, 256)


if __name__ == "__main__":
    check()
    print("All eight exact results and input bounds verified.")
