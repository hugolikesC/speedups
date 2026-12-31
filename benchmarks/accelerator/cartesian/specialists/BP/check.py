"""Evaluate BY's supplied expression independently on each tiny offer tuple."""

import os
import sys
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import prod
from random import Random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from specialist import solve


def evaluate(node, rows):
    if type(node) is int:
        return node
    op, a, b = node
    if op == "col":
        return rows[a][b]
    x = evaluate(a, rows)
    y = evaluate(b, rows)
    if op == "*":
        return x * y
    if op == "+":
        return x + y
    assert op == "-"
    return x - y


def compare(tables, expr):
    assert len(tables) == 4 and prod(map(len, tables)) <= 1024
    expected = sum(evaluate(expr, rows) for rows in product(*tables))
    actual = solve(tables, expr)
    assert type(actual) is int and actual == expected, (tables, actual, expected)
    return actual


def hand_checks(expr):
    zero = ((0, 0, 0, 0),)
    for i in range(4):
        tables = (zero,) * i + ((),) + (zero,) * (3 - i)
        assert compare(tables, expr) == 0

    # Zero aggregate rate and carton mass do not erase their same-row products.
    quotes = ((0, 0, 2, 3), (0, 0, -2, -3))
    assert compare((zero, zero, zero, quotes), expr) == -12

    # Each column sums to zero, yet both rows have a positive margin.
    tea = ((2, 5, -7, 11), (-2, -5, 7, -11))
    assert compare((zero, tea, zero * 3, zero), expr) == 144000
    assert compare((zero * 2, zero, tea, zero * 3), expr) == 288000

    limit = 1_000_000
    mug = ((0, 0, 0, -limit),)
    pack = ((limit, limit, 0, 0),)
    total = compare((mug, pack, zero, zero), expr)
    assert total == 10 * (100 + limit) * limit**2 > 2**63


def random_tables(seed):
    rng = Random(seed)
    values = rng.choice(((-1_000_000, -9, -1, 0, 2, 100, 1_000_000),
                         (-2, -1, 0, 1, 2), None))
    sizes = [rng.randint(1, 4) for _ in range(4)]
    if len(set(sizes)) == 1:
        sizes[1] = 1 + sizes[0] % 4
    if seed % 11 == 0:
        sizes[rng.randrange(4)] = 0
    tables = []
    for size in sizes:
        rows = []
        for _ in range(size):
            if rows and rng.randrange(4) == 0:
                rows.append(rng.choice(rows))
            elif values is None:
                rows.append(tuple(rng.randint(-1_000_000, 1_000_000) for _ in range(4)))
            else:
                rows.append(tuple(rng.choice(values) for _ in range(4)))
        rng.shuffle(rows)
        tables.append(tuple(rows))
    return tuple(tables)


def check(path):
    spec = spec_from_file_location("by_workload", path)
    app = module_from_spec(spec)
    spec.loader.exec_module(app)
    _, expr = app.generate(1, 1)
    for seed in (1, 2, 31, 117):
        for n in (1, 2, 5, 9, 16):
            tables, supplied = app.generate(seed, n)
            assert supplied == expr
            compare(tables, supplied)
    hand_checks(expr)
    for seed in range(320):
        tables = random_tables(seed)
        expected = compare(tables, expr)
        assert solve(tuple(rows[::-1] for rows in tables), expr) == expected
    print("Passed 20 application inputs, 320 random inputs and focused checks.")


if __name__ == "__main__":
    check(sys.argv[1])
