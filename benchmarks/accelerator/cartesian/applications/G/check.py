"""Check geometry, expression limits and direct assembly errors."""

import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def shape(node):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 1
    assert type(node) is tuple and len(node) == 3
    op, a, b = node
    assert type(op) is str
    if op == "col":
        assert type(a) is int and type(b) is int and 0 <= a < 4 and 0 <= b < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    na, da, ta = shape(a)
    nb, db, tb = shape(b)
    return 1 + na + nb, 1 + max(da, db), ta * tb if op == "*" else ta + tb


def evaluate(node, rows):
    if type(node) is int:
        return node
    op, a, b = node
    if op == "col":
        return rows[a][b]
    x, y = evaluate(a, rows), evaluate(b, rows)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    return x * y


def check(seed, n):
    sample = generate(seed, n)
    assert type(sample) is tuple and len(sample) == 2
    assert sample == generate(seed, n)
    tables, expr = sample
    assert type(tables) is tuple and len(tables) == 4
    for table, nominal in zip(tables, (16000, 10000, 1000, 5000)):
        assert type(table) is tuple and len(table) == n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and 0 < x <= 1_000_000 for x in row)
            assert max(abs(x - nominal) for x in row) <= 30
            nw, ne, se, sw = row
            assert sum(row) % 4 == 0
            assert nw + se - ne - sw in (-4, 0, 4)

    nodes, depth, terms = shape(expr)
    assert nodes <= 127 and depth <= 32 and terms == 64
    if n <= 4:
        direct = computed = 0
        for rows in product(*tables):
            error = sum((pocket - base - shim - wear) ** 2
                        for pocket, base, shim, wear in zip(*rows))
            value = evaluate(expr, rows)
            assert type(value) is int and value == error
            direct += error
            computed += value
        assert computed == direct
    return expr


def main():
    for seed in range(12):
        for n in (1, 2, 4):
            check(seed, n)
    expr = check(71, 8192)
    ideal = ((16000,) * 4, (10000,) * 4, (1000,) * 4, (5000,) * 4)
    assert evaluate(expr, ideal) == 0
    assert evaluate(expr, ideal[:3] + ((5003, 4996, 5000, 5000),)) == 25
    assert len({generate(seed, 2)[0] for seed in range(6)}) > 1
    print("Passed 36 small direct comparisons and generation checks at n=8192.")


if __name__ == "__main__":
    main()
