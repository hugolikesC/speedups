"""Validate each tree and compare paired expressions on every physical choice."""

import sys
from itertools import product
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def shape(expr, width):
    if type(expr) is int:
        assert abs(expr) <= 1000000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < width
        assert type(b) is int and 0 <= b < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    x, dx, tx = shape(a, width)
    y, dy, ty = shape(b, width)
    return x + y + 1, max(dx, dy) + 1, tx * ty if op == "*" else tx + ty


def validate(case):
    assert type(case) is tuple and len(case) == 3
    label, tables, expr = case
    assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
    assert type(tables) is tuple and 1 <= len(tables) <= 8
    for table in tables:
        assert type(table) is tuple and len(table) <= 65536
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1000000 for x in row)
    assert prod(max(1, len(table)) for table in tables) <= 4096
    nodes, depth, terms = shape(expr, len(tables))
    assert nodes <= 127 and depth <= 32 and terms <= 256
    if label == "regrouped":
        assert nodes == 127 and terms == 256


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


def compare(pair, expected):
    (_, a, f), (label, b, g) = pair
    if label == "renumbered":
        assert tuple(map(len, b)) == (len(a[2]), len(a[0]), len(a[1]))
    else:
        assert a == b
    total = 0
    for index in product(*(range(len(table)) for table in a)):
        rows = tuple(table[i] for table, i in zip(a, index))
        if label == "renumbered":
            i, j, k = index
            other = b[0][k], b[1][i], b[2][j]
        else:
            other = rows
        value = evaluate(f, rows)
        assert value == evaluate(g, other)
        total += value
    assert total == expected, (label, total, expected)


def main():
    batch = tuple(cases())
    assert len(batch) == 8 and batch == tuple(cases())
    for case in batch:
        validate(case)
    assert len({label for label, _, _ in batch}) == 8
    # The first three row subtotals are 0, 50 and -14 before the unused table.
    # The second pair is a difference of products of sums of squares.
    expected = (2 * (50 - 14), -3 * (10 * 13 - 5 * 21), 7 * 4096, 40320)
    for i, total in enumerate(expected):
        compare(batch[2 * i:2 * i + 2], total)
    print("All eight inputs validated and all four identities held pointwise.")


if __name__ == "__main__":
    main()
