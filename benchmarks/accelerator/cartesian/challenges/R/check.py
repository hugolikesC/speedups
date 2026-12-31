"""Validate expression bounds, joint distributions and exact expected totals."""

import sys
from itertools import combinations, product
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def dimensions(expr, table_count):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is type(b) is int
        assert 0 <= a < table_count and 0 <= b < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    na, da, ta = dimensions(a, table_count)
    nb, db, tb = dimensions(b, table_count)
    return 1 + na + nb, 1 + max(da, db), ta * tb if op == "*" else ta + tb


def check_shape(case):
    assert type(case) is tuple and len(case) == 3
    name, tables, expr = case
    assert type(name) is str and name.isascii() and name.isalpha() and name.islower()
    assert type(tables) is tuple and 1 <= len(tables) <= 8
    for table in tables:
        assert type(table) is tuple and len(table) <= 65536
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    assert prod(max(1, len(table)) for table in tables) <= 4096
    nodes, depth, terms = dimensions(expr, len(tables))
    assert nodes <= 127 and depth <= 32 and terms <= 256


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


def check_pair(first, second):
    name, tables, expr = first
    _, other, second_expr = second
    assert expr == second_expr and len(tables) == len(other)
    for a, b in zip(tables, other):
        reference = sorted(row[0] for row in a)
        for table in (a, b):
            for column in range(4):
                assert sorted(row[column] for row in table) == reference
    a, b = tables[0], other[0]
    if name == "outer":
        for i, j in product(range(4), repeat=2):
            assert sum(r[i] * r[j] for r in a) == sum(r[i] * r[j] for r in b)
    if name == "even":
        assert dimensions(expr, 1)[2] == 256
        for i, j, k in combinations(range(4), 3):
            assert sorted((r[i], r[j], r[k]) for r in a) == sorted((r[i], r[j], r[k]) for r in b)


def main():
    # In the determinant cases each squared norm is 160 and the inner
    # product is 80 or -80. Expanding the square gives the last two totals.
    expected = {
        "aligned": 12, "reversed": -12,
        "outer": 24 * 10**18, "inner": -24 * 10**18,
        "even": 256, "odd": 0,
        "twice": 2 * (160**2 - 80**2), "reflected": 2 * (160**2 + 80**2),
    }
    items = tuple(cases())
    assert len(items) == 8 and items == tuple(cases())
    for case in items:
        check_shape(case)
    assert tuple(c[0] for c in items) == tuple(expected)
    for first, second in zip(items[::2], items[1::2]):
        check_pair(first, second)
        for name, tables, expr in (first, second):
            actual = sum(evaluate(expr, choice) for choice in product(*tables))
            assert actual == expected[name], (name, actual, expected[name])
        assert expected[first[0]] != expected[second[0]]
    print("All eight totals and four matched distributions passed.")


if __name__ == "__main__":
    main()
