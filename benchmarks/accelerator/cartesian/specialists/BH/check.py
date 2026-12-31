"""Differential checks against the application expression, with tiny products."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import prod
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


LIMIT = 1_000_000


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, left, right = expr
    if op == "col":
        return rows[left][right]
    a = evaluate(left, rows)
    b = evaluate(right, rows)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    assert op == "*"
    return a * b


def verify(tables, expr):
    assert prod(map(len, tables)) <= 4096
    expected = sum(evaluate(expr, rows) for rows in product(*tables))
    actual = solve(tables, expr)
    assert type(actual) is int and actual == expected, (tables, actual, expected)
    return actual


def application(path):
    spec = spec_from_file_location("harvest_workload", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    _, schema = module.generate(1, 1)
    for seed in (1, 2, 19):
        for size in (1, 4, 16, 17, 33):
            tables, expr = module.generate(seed, size)
            assert len(tables) == 3 and expr == schema
            verify(tables, expr)
    return schema


def hand(expr):
    plots = ((2, 3, 100, 4),)
    plans = ((8, 7, 5, -1),)
    seasons = ((5, 3, -2, 25),)
    assert verify((plots, plans, seasons), expr) == 14550
    assert verify((plots * 2, plans * 3, seasons * 5), expr) == 14550 * 30
    for r in (1, 9):
        assert verify((plots, plans, ((r, 3, -2, 25),)), expr) == 2550
    tables = plots, plans, seasons
    for i in range(3):
        assert verify(tables[:i] + ((),) + tables[i + 1:], expr) == 0

    # Area and retention both sum to zero. The water cross term survives.
    plots = ((1, 1, 0, 0), (-1, 0, 0, 0))
    plans = ((0, 0, 1, 0),)
    seasons = ((1, 0, 0, 99), (0, 0, 0, 101))
    assert verify((plots, plans, seasons), expr) == -2

    # Opposite penalties with different targets still have a net effect.
    assert verify((((1, 2, 0, 0),), ((1, 0, 1, 0), (5, 0, -1, 0)),
                   ((0, 0, 0, 99),)), expr) == 8

    m = LIMIT
    extreme = (((m, m, 0, 0),), ((-m, 0, m, 0),), ((m, 0, 0, -m),))
    assert verify(extreme, expr) == -9 * m**4 * (100 + m)


def arbitrary(expr):
    choices = (-LIMIT, -23, -1, 0, 1, 5, 99, 100, 101, LIMIT)
    for seed in range(280):
        rng = Random(seed)

        def value():
            if rng.randrange(2):
                return rng.choice(choices)
            return rng.randint(-LIMIT, LIMIT)

        def table(size):
            rows = tuple(tuple(value() for _ in range(4)) for _ in range(size))
            if size >= 2 and rng.randrange(2):
                rows = rows[:-1] + rows[:1]
            return rows

        sizes = [rng.randint(1, 5) for _ in range(3)]
        if seed % 11 == 0:
            sizes[seed % 3] = 0
        tables = tuple(table(size) for size in sizes)
        try:
            result = verify(tables, expr)
            flipped = tuple(rows[::-1] for rows in tables)
            assert solve(flipped, expr) == result
        except AssertionError as error:
            raise AssertionError(f"seed {seed}") from error


if __name__ == "__main__":
    schema = application(sys.argv[1])
    hand(schema)
    arbitrary(schema)
    print("Application, hand cases and 280 randomized comparisons passed")
