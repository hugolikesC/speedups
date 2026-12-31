"""Structural checks and an independent loss calculation in capacity fractions."""

import os
import sys
from fractions import Fraction
from math import lcm

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


def shape(expr):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, left, right = expr
    assert type(op) is str
    if op == "col":
        assert type(left) is int and 0 <= left < 2
        assert type(right) is int and 0 <= right < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    u, a, x = shape(left)
    v, b, y = shape(right)
    return 1 + u + v, 1 + max(a, b), x * y if op == "*" else x + y


def evaluate(expr, pair):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return pair[a][b]
    x = evaluate(a, pair)
    y = evaluate(b, pair)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    return x * y


def normalized_loss(a, b):
    cpu_error = Fraction(a[2] - a[0], 4000) + Fraction(b[2] - b[0], 4000)
    ram_error = Fraction(a[3] - a[1], 16384) + Fraction(b[3] - b[1], 16384)
    return cpu_error**2 + ram_error**2


def validate(seed, n):
    batch = generate(seed, n)
    assert type(batch) is tuple and len(batch) == 2 and batch == generate(seed, n)
    tables, expr = batch
    assert type(tables) is tuple and len(tables) == 2
    for rows in tables:
        assert type(rows) is tuple and len(rows) == n
        for i, row in enumerate(rows):
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and 0 <= x <= 1_000_000 for x in row)
            if i:
                assert rows[i - 1][2:] == row[:2]
    nodes, depth, terms = shape(expr)
    assert nodes <= 127 and depth <= 32 and terms == 32
    if n <= 8:
        actual = 0
        expected = Fraction(0)
        for a in tables[0]:
            for b in tables[1]:
                loss = evaluate(expr, (a, b))
                assert type(loss) is int and loss >= 0
                actual += loss
                expected += normalized_loss(a, b)
        assert Fraction(actual, lcm(4000, 16384)**2) == expected


if __name__ == "__main__":
    _, formula = generate(12, 1)
    change = (200, 400, 700, 720)
    assert evaluate(formula, (change, (900, 2500, 400, 2180))) == 0
    assert evaluate(formula, (change, (900, 2500, 400, 2300))) == 15_000**2
    assert evaluate(formula, (change, (900, 2500, 100, 2180))) == 153_600**2
    for seed in range(32):
        for size in (1, 3, 8):
            validate(seed, size)
    validate(73, 8192)
    for size in (0, 8193, True):
        try:
            generate(7, size)
        except ValueError:
            continue
        raise AssertionError(size)
    print("Checks passed")
