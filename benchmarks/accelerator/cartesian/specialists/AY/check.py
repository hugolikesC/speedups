"""Check BP's algebra directly against the supplied expression tree."""

import importlib.util
import os
import sys
from itertools import product
from math import prod
from random import Random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from specialist import solve


def evaluate(expr, choice):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return choice[a][b]
    left = evaluate(a, choice)
    right = evaluate(b, choice)
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    assert op == "*"
    return left * right


def compare(tables, expr, hand=None):
    assert prod(max(1, len(t)) for t in tables) <= 4096
    expected = sum(evaluate(expr, choice) for choice in product(*tables))
    if hand is not None:
        assert expected == hand, (expected, hand)
    actual = solve(tables, expr)
    assert type(actual) is int and actual == expected, (tables, actual, expected)


def examples(expr):
    mixes = ((2, 0, 0, 3),)
    cells = ((4, 0, 0, 5), (-4, 0, 0, -5))
    schedules = ((1, 2, 3, 4), (-1, -2, -3, -4))
    tables = (mixes, cells, schedules)
    # Column sums are zero in the cell and schedule tables. Products are not.
    compare(tables, expr, 21_316_000)
    compare((mixes, cells, ((1, 2, 3, -4), (1, 2, -3, 4))), expr, 20_739_520)
    compare((((2, -3, 9, 5), (-2, 3, -9, -2)), ((1, 2, 3, -4),),
             ((1, 0, 1, 0),)), expr, 10_416_000)
    for i in range(3):
        compare(tables[:i] + ((),) + tables[i + 1:], expr, 0)
    compare(tables + ((),), expr, 0)
    dummy = ((8, -1, 4, 9),) * 2
    compare(tables + (dummy,) * 5, expr, 21_316_000 * 32)
    extreme = ((1_000_000,) * 4,) * 2
    compare((extreme, extreme, extreme), expr)


def arbitrary(seed, expr):
    rng = Random(seed)
    values = (-1_000_000, -17, -1, 0, 1, 15, 1_000_000)
    sizes = rng.sample(range(1, 6), 3)
    if seed % 13 == 0:
        sizes[seed % 3] = 0
    tables = []
    for size in sizes:
        rows = []
        for _ in range(size):
            if rows and rng.randrange(4) == 0:
                rows.append(rows[0])
            elif seed % 2:
                rows.append(tuple(rng.randint(-1_000_000, 1_000_000) for _ in range(4)))
            else:
                rows.append(tuple(rng.choice(values) for _ in range(4)))
        rng.shuffle(rows)
        tables.append(tuple(rows))
    compare(tuple(tables), expr)
    if seed % 7 == 0:
        compare(tuple(tables) + (tables[-1],), expr)


if __name__ == "__main__":
    spec = importlib.util.spec_from_file_location("bp_workload", sys.argv[1])
    application = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(application)
    _, schema = application.generate(0, 1)
    for seed in (1, 2, 3, 17):
        for n in (1, 2, 3, 6, 9):
            tables, expr = application.generate(seed, n)
            assert expr == schema
            compare(tables, expr)
    examples(schema)
    for seed in range(256):
        arbitrary(seed, schema)
