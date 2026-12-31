"""Validate all eight fixtures and enumerate their small Cartesian products."""

import re
import sys
from itertools import product
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def inspect(expr, n):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1, set()
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is type(b) is int and 0 <= a < n and 0 <= b < 4
        return 1, 1, 1, {a}
    assert op in ("+", "-", "*")
    na, da, ta, sa = inspect(a, n)
    nb, db, tb, sb = inspect(b, n)
    terms = ta * tb if op == "*" else ta + tb
    return 1 + na + nb, 1 + max(da, db), terms, sa | sb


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


def direct(tables, expr):
    return sum(value(expr, rows) for rows in product(*tables))


def main():
    # Hand totals, followed by the total if each empty table were replaced
    # with one physical zero row. Every replacement changes the answer.
    expected = {
        "literal_gap": (0, -30),
        "literal_zeros": (-60, None),
        "outer_gap": (0, 44),
        "outer_triple": (132, None),
        "addend_gap": (0, 53),
        "cancel_gap": (0, -192),
        "cancel_large": (-384, None),
        "two_gaps": (0, 107 * 24 * 21 * 22 * 20 * 5 * 21),
    }
    batch = tuple(cases())
    assert len(batch) == 8 and batch == tuple(cases())
    seen = set()
    for case in batch:
        assert type(case) is tuple and len(case) == 3
        label, tables, expr = case
        assert type(label) is str and re.fullmatch(r"[a-z][a-z0-9_]{1,30}", label)
        assert label not in seen
        seen.add(label)
        assert type(tables) is tuple and 1 <= len(tables) <= 8
        for table in tables:
            assert type(table) is tuple and len(table) <= 65_536
            for row in table:
                assert type(row) is tuple and len(row) == 4
                assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
        assert prod(max(1, len(t)) for t in tables) <= 4096
        nodes, depth, terms, sources = inspect(expr, len(tables))
        assert nodes <= 127 and depth <= 32 and terms <= 256
        missing = {i for i, table in enumerate(tables) if not table}
        assert not missing.intersection({0, len(tables) - 1})
        answer, replacement = expected[label]
        assert direct(tables, expr) == answer, label
        if replacement is not None:
            assert missing and answer == 0 and replacement != 0
            restored = tuple(t or ((0, 0, 0, 0),) for t in tables)
            assert direct(restored, expr) == replacement, label
        else:
            assert not missing and answer != 0
        if label == "outer_gap":
            assert missing.isdisjoint(sources)
        if label == "two_gaps":
            assert terms == 256 and missing & sources and missing - sources
    assert seen == expected.keys()
    print("All eight fixtures and five zero-row substitutions passed.")


if __name__ == "__main__":
    main()
