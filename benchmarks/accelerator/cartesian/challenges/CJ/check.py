"""Validate every expression and compare enumeration with algebraic totals."""

from itertools import product
from math import prod
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import cases


def dimensions(expr, n_tables):
    if type(expr) is int:
        assert -1_000_000 <= expr <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, left, right = expr
    assert type(op) is str
    if op == "col":
        assert type(left) is int and 0 <= left < n_tables
        assert type(right) is int and 0 <= right < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    a, b, c = dimensions(left, n_tables)
    d, e, f = dimensions(right, n_tables)
    terms = c * f if op == "*" else c + f
    return 1 + a + d, 1 + max(b, e), terms


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, x, y = expr
    if op == "col":
        return rows[x][y]
    a = evaluate(x, rows)
    b = evaluate(y, rows)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    assert op == "*"
    return a * b


def main():
    m = 1_000_000
    expected = {
        "symmetric": 2,
        "unused": 2 * 5 * 3,
        "correlated": -1 + 0 - 1,
        "centered": 2 * (-3 * m),
        "fifth": 1,
        # Difference of squares, summed over three offsets and four z values.
        "coupled": 4 * 2 - 3 * (2 * m * m + 1),
        "grid": (4 * 3) ** 4,
        "scale": -(m**62) - 2,
    }
    inputs = tuple(cases())
    assert len(inputs) == 8 and inputs == tuple(cases())
    seen = set()
    for case in inputs:
        assert type(case) is tuple and len(case) == 3
        label, tables, expr = case
        assert type(label) is str and label.isascii() and label.islower()
        assert 1 <= len(label) <= 30 and label.isidentifier() and label not in seen
        seen.add(label)
        assert type(tables) is tuple and 1 <= len(tables) <= 8
        for table in tables:
            assert type(table) is tuple and len(table) <= 65536
            for row in table:
                assert type(row) is tuple and len(row) == 4
                assert all(type(v) is int and abs(v) <= m for v in row)
        choices = prod(max(1, len(t)) for t in tables)
        assert choices <= 4096
        nodes, depth, terms = dimensions(expr, len(tables))
        assert nodes <= 127 and depth <= 32 and terms <= 256
        if label == "grid":
            assert choices == 4096 and terms == 256
        if label == "scale":
            assert (nodes, depth, terms) == (127, 32, 2)
        total = sum(evaluate(expr, rows) for rows in product(*tables))
        assert type(total) is int and total == expected[label], (label, total)
    assert seen == expected.keys()
    print("All eight inputs passed structural checks and exact enumeration")


if __name__ == "__main__":
    main()
