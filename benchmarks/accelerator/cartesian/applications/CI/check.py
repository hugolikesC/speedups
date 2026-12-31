"""Validate the generated inputs and compare tiny cases to a seven-day tally."""

import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def inspect_tree(node, used):
    if type(node) is int:
        assert -1_000_000 <= node <= 1_000_000
        return 1, 1, 1
    assert type(node) is tuple and len(node) == 3
    op, a, b = node
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < 2
        assert type(b) is int and 0 <= b < 4
        used.add((a, b))
        return 1, 1, 1
    assert op in ("+", "-", "*")
    na, da, ta = inspect_tree(a, used)
    nb, db, tb = inspect_tree(b, used)
    return na + nb + 1, 1 + max(da, db), ta * tb if op == "*" else ta + tb


def evaluate(node, pair):
    if type(node) is int:
        return node
    op, a, b = node
    if op == "col":
        return pair[a][b]
    left, right = evaluate(a, pair), evaluate(b, pair)
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    return left * right


def check(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 2
    assert generate(seed, n) == result
    tables, expr = result
    assert type(tables) is tuple and len(tables) == 2
    for table, size in zip(tables, (n, (n + 7) // 8)):
        assert type(table) is tuple and len(table) == size
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
            assert row[2] > 0 and row[3] >= 0
    used = set()
    nodes, depth, terms = inspect_tree(expr, used)
    assert nodes <= 127 and depth <= 32 and terms <= 64
    assert used == set(product(range(2), range(4)))
    assert evaluate(expr, ((0, 0, 2, 3), (3, 4, 5, 7))) == 2300
    assert evaluate(expr, ((-1, -3, 1, 9), (-1, -3, 7, 4))) == 0
    assert evaluate(expr, ((-3, 0, 1, 8), (0, 4, 2, 0))) == 250

    if n <= 32:
        actual = sum(evaluate(expr, pair) for pair in product(*tables))
        expected = 0
        for day in range(7):
            column = 2 if day < 5 else 3
            for block in tables[0]:
                for counter in tables[1]:
                    distance = sum((block[i] - counter[i]) ** 2 for i in (0, 1))
                    expected += block[column] * counter[column] * distance
        assert type(actual) is int and actual == expected
    return tables


if __name__ == "__main__":
    for size in (1, 2, 7, 8, 9, 17, 25, 32):
        for seed in range(16):
            check(seed, size)
    blocks, counters = check(57, 8192)
    assert any(c[3] == 0 for c in counters)
    assert any(b[3] > b[2] for b in blocks)
    assert any(b[3] < b[2] for b in blocks)
    print("All checks passed")
