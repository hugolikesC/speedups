"""Check bounds first, then compare all combinations to algebraic answers."""

import sys
from itertools import product
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def shape(expr, width):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < width
        assert type(b) is int and 0 <= b < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    na, da, ta = shape(a, width)
    nb, db, tb = shape(b, width)
    return 1 + na + nb, 1 + max(da, db), ta * tb if op == "*" else ta + tb


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    left = evaluate(a, rows)
    right = evaluate(b, rows)
    if op == "*":
        return left * right
    if op == "+":
        return left + right
    return left - right


def main():
    m = 10**6
    # Independent identities for all eight sums, including the geometric series.
    expected = {
        "literal": -6 * m**63,
        "lastfield": 2**7 * (2 * m**64 + 2),
        "odd": -1,
        "opposite": 2 * (m**2 + 1),
        "unitgap": -6,
        "binomial": 2 * ((2*m)**8 + (m-1)**8 + (m+1)**8),
        "nested": (-m)**15 + 3 * (1 - (-m)**15) // (1 + m),
        "balance": -1,
    }
    inputs = tuple(cases())
    assert len(inputs) == 8 and inputs == tuple(cases())
    maxima = []
    for item in inputs:
        assert type(item) is tuple and len(item) == 3
        label, tables, expr = item
        assert type(label) is str and label.isascii() and label.isalpha()
        assert label.islower() and len(label) <= 16 and label in expected
        assert type(tables) is tuple and 1 <= len(tables) <= 8
        for table in tables:
            assert type(table) is tuple and len(table) <= 65_536
            for row in table:
                assert type(row) is tuple and len(row) == 4
                assert all(type(v) is int and abs(v) <= m for v in row)
        size = prod(max(1, len(table)) for table in tables)
        assert size <= 4096
        nodes, depth, terms = shape(expr, len(tables))
        assert nodes <= 127 and depth <= 32 and terms <= 256
        maxima.append((size, nodes, depth, terms))
        actual = sum(evaluate(expr, rows) for rows in product(*tables))
        assert actual == expected.pop(label), label
    assert not expected
    assert tuple(map(max, zip(*maxima))) == (4096, 127, 32, 256)


if __name__ == "__main__":
    main()
