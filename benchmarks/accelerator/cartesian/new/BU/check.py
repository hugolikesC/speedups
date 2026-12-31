"""Validate the formula against masses at signed positions about the frame."""

import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def inspect(node):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 1
    assert type(node) is tuple and len(node) == 3
    op, a, b = node
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < 3
        assert type(b) is int and 0 <= b < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    na, da, ta = inspect(a)
    nb, db, tb = inspect(b)
    return 1 + na + nb, 1 + max(da, db), ta * tb if op == "*" else ta + tb


def evaluate(node, rows):
    if type(node) is int:
        return node
    op, a, b = node
    if op == "col":
        return rows[a][b]
    left, right = evaluate(a, rows), evaluate(b, rows)
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    return left * right


def direct(shift, left, right):
    arm_l, arm_r, trips, minutes = shift
    points = (
        (left[0], -arm_l - left[2]),
        (left[1], -arm_l - left[3]),
        (right[0], arm_r + right[2]),
        (right[1], arm_r + right[3]),
    )
    imbalance = sum(mass * position for mass, position in points)
    return trips * minutes * imbalance**2


def validated(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 2
    assert result == generate(seed, n)
    tables, expr = result
    assert type(tables) is tuple and len(tables) == 3
    assert tuple(map(len, tables)) == ((n + 5) // 6, n, n)
    assert tables[1] == tables[2]
    for table in tables:
        assert type(table) is tuple
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and 0 <= v <= 1_000_000 for v in row)
    assert all(min(row) > 0 for row in tables[0])
    assert all(0 <= load <= shell for _, _, shell, load in tables[1])
    nodes, depth, terms = inspect(expr)
    assert nodes <= 127 and depth <= 32 and terms == 64
    return tables, expr


def main():
    for seed in (0, 1, 42):
        for n in (1, 4, 9, 16):
            tables, expr = validated(seed, n)
            total = expected = 0
            for rows in product(*tables):
                value = evaluate(expr, rows)
                physical = direct(*rows)
                assert type(value) is int and value == physical
                total += value
                expected += physical
            assert total == expected

    tables, expr = validated(11, 8192)
    rows = tables[0][-1], tables[1][0], tables[2][-1]
    assert evaluate(expr, rows) == direct(*rows)

    bag = (800, 1200, 80, 40)
    assert evaluate(expr, ((60, 60, 2, 15), bag, bag)) == 0
    assert evaluate(expr, ((65, 55, 2, 15), bag, bag)) == 30 * (2000 * 10)**2
    lighter = (800, 700, 80, 40)
    assert evaluate(expr, ((60, 60, 2, 15), bag, lighter)) == 30 * (500 * 100)**2


if __name__ == "__main__":
    main()
