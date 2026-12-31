"""Verify structure, units and small sums against direct contact geometry."""

from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def shape(node):
    if type(node) is int:
        assert -1_000_000 <= node <= 1_000_000
        return 1, 1, 1
    assert type(node) is tuple and len(node) == 3
    op, x, y = node
    assert type(op) is str
    if op == "col":
        assert type(x) is int and 0 <= x < 3
        assert type(y) is int and 0 <= y < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    nx, dx, tx = shape(x)
    ny, dy, ty = shape(y)
    return 1 + nx + ny, 1 + max(dx, dy), tx * ty if op == "*" else tx + ty


def evaluate(node, rows):
    if type(node) is int:
        return node
    op, x, y = node
    if op == "col":
        return rows[x][y]
    a, b = evaluate(x, rows), evaluate(y, rows)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    assert op == "*"
    return a * b


def geometric_error(pads, probes, shifts):
    # Express the probe locations in board coordinates first.
    relative = tuple(pin - delta for pin, delta in zip(probes, shifts))
    return sum((pin - pad) ** 2 for pin, pad in zip(relative, pads))


def check(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 2
    assert result == generate(seed, n)
    tables, expr = result
    assert type(tables) is tuple and len(tables) == 3
    assert tuple(map(len, tables)) == (n, (n + 15) // 16, (n + 3) // 4)
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= 65_536
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -1_000_000 <= v <= 1_000_000 for v in row)
    for dx, left, right_x, right in tables[2]:
        assert dx == right_x and abs(left - right) <= 12
    nodes, depth, terms = shape(expr)
    assert nodes <= 127 and depth <= 32 and terms == 36
    if n <= 33:
        total = expected = 0
        for rows in product(*tables):
            actual = evaluate(expr, rows)
            direct = geometric_error(*rows)
            assert type(actual) is int and actual == direct
            total += actual
            expected += direct
        assert total == expected


def main():
    for n in (1, 5, 17, 33, 8192):
        for seed in (2, 43, 186):
            check(seed, n)
    _, expr = generate(2, 1)
    pads = (10_000, 25_000, 90_000, 25_000)
    shifts = (3, -4, 3, 4)
    assert evaluate(expr, (pads, pads, shifts)) == 50
    aligned = (10_003, 24_996, 90_003, 25_004)
    assert evaluate(expr, (pads, aligned, shifts)) == 0
    for bad in (0, -1, 8193, False):
        try:
            generate(2, bad)
        except ValueError:
            continue
        raise AssertionError("Invalid size accepted")
    print("Checks passed")


if __name__ == "__main__":
    main()
