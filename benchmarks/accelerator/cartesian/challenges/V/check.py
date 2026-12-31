"""Validate the fixtures and evaluate each physical row choice directly."""

import sys
from itertools import product
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def inspect(expr, sources):
    if type(expr) is int:
        assert abs(expr) <= 1000000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, left, right = expr
    assert type(op) is str
    if op == "col":
        assert type(left) is int and 0 <= left < sources
        assert type(right) is int and 0 <= right < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    na, da, ta = inspect(left, sources)
    nb, db, tb = inspect(right, sources)
    terms = ta * tb if op == "*" else ta + tb
    return na + nb + 1, 1 + max(da, db), terms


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


def main():
    # The activated product sums to -2 times two copies of (2*8 - 6*19).
    # Both versions also contribute 7 on each of 12 physical choices.
    expected = {
        "single": -24,
        "muted": 84,
        "activated": 476,
        "hiddenzero": 0,
        "balanced": 24,
        "partial": 27,
        "empty": 0,
        "wide": 2 * 10**384,
    }
    entries = tuple(cases())
    assert len(entries) == 8 and entries == tuple(cases())
    seen = set()
    for case in entries:
        assert type(case) is tuple and len(case) == 3
        label, tables, expr = case
        assert type(label) is str and label.isascii() and label.isalpha()
        assert label.islower() and len(label) <= 20 and label not in seen
        seen.add(label)
        assert type(tables) is tuple and 1 <= len(tables) <= 8
        for table in tables:
            assert type(table) is tuple and len(table) <= 65536
            for row in table:
                assert type(row) is tuple and len(row) == 4
                assert all(type(x) is int and abs(x) <= 1000000 for x in row)
        budget = prod(max(1, len(t)) for t in tables)
        nodes, depth, terms = inspect(expr, len(tables))
        assert budget <= 4096 and nodes <= 127 and depth <= 32 and terms <= 256
        if label == "hiddenzero":
            assert (budget, terms) == (4096, 256)
        if label == "wide":
            assert nodes == 127 and terms == 1
        total = sum(evaluate(expr, rows) for rows in product(*tables))
        assert type(total) is int and total == expected[label], (label, total)
    assert seen == set(expected)
    print("All eight cases passed structural and exhaustive checks")


if __name__ == "__main__":
    main()
