"""Validate the input contract and the heat balance on small scenarios."""

import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def shape(expr):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, x, y = expr
    assert type(op) is str
    if op == "col":
        assert type(x) is int and 0 <= x < 3
        assert type(y) is int and 0 <= y < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    a, d, p = shape(x)
    b, e, q = shape(y)
    return a + b + 1, max(d, e) + 1, p * q if op == "*" else p + q


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, x, y = expr
    if op == "col":
        return rows[x][y]
    a, b = evaluate(x, rows), evaluate(y, rows)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    return a * b


def direct(house, package, interval):
    length, width, height, glazing = house
    inside, outside, ground, hours = interval
    opaque = 2 * length * height + 2 * width * height - glazing
    areas = (opaque, glazing, length * width, length * width)
    temperatures = (outside, outside, outside, ground)
    return sum(area * u * (inside - boundary) * hours
               for area, u, boundary in zip(areas, package, temperatures))


def check(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 2
    assert generate(seed, n) == result
    tables, expr = result
    nodes, depth, terms = shape(expr)
    assert nodes <= 127 and depth <= 32 and terms <= 64
    assert type(tables) is tuple and len(tables) == 3
    for table in tables:
        assert type(table) is tuple and len(table) == n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
    for length, width, height, glazing in tables[0]:
        assert length >= width > 0 and 0 < glazing < 2 * (length + width) * height
    assert all(min(package) > 0 for package in tables[1])
    assert all(hours > 0 for _, _, _, hours in tables[2])
    if n <= 5:
        actual = expected = 0
        for rows in product(*tables):
            value = evaluate(expr, rows)
            reference = direct(*rows)
            assert type(value) is int and value == reference
            actual += value
            expected += reference
        assert actual == expected
    return expr


if __name__ == "__main__":
    for seed in range(24):
        for size in (1, 2, 5):
            check(seed, size)
    formula = check(101, 8192)
    # A 10 m by 8 m house with ten square metres of glazing.
    home = (100, 80, 25, 1000)
    package = (400, 2000, 200, 300)
    for weather, expected in (((200, 0, 100, 1), 1_600_000_000),
                              ((200, 400, 300, 1), -1_600_000_000),
                              ((200, 200, 200, 8), 0)):
        assert evaluate(formula, (home, package, weather)) == expected
    print("Passed 72 tiny batches, maximum-size generation and three unit checks")
