"""Test the fixed formula by evaluating the supplied expression tree directly."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def evaluate(node, choice):
    if type(node) is int:
        return node
    op, left, right = node
    if op == "col":
        return choice[left][right]
    x = evaluate(left, choice)
    y = evaluate(right, choice)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def verify(tables, expr):
    assert prod(map(len, tables)) <= 512
    expected = sum(evaluate(expr, rows) for rows in product(*tables))
    actual = solve(tables, expr)
    assert type(actual) is int and actual == expected, (tables, actual, expected)
    return actual


def fixed(expr):
    trays = ((3, 5, 2, 1),)
    pulses = ((13, 2, -1, 500),)
    assert verify((trays, pulses), expr) == 45_000
    assert verify((trays * 3, pulses * 5, trays * 2), expr) == 45_000 * 30
    for data in (((), pulses), (trays, ()), (trays, pulses, ())):
        assert verify(data, expr) == 0

    # Flow and slope sums cancel while their delay products survive.
    mixed = ((1, 6, 2, 2), (-1, 6, 2, 8))
    assert verify((mixed, ((9, 2, 1, 500),)), expr) == 24_000
    # Opposite recovery weights cancel except in terms containing the step.
    mixed = ((6, 1, 1, 999), (7, 2, -1, 1001))
    assert verify((((2, 7, 4, 3),), mixed), expr) == 32
    assert verify((((1, 4, 0, 0), (-1, 4, 0, 0)), pulses), expr) == 0

    # A closed form checks a large signed result without expanding the tables.
    m = 1_000_000
    data = (((m, -m, m, -m),) * 257, ((-m, m, -m, m),) * 511)
    answer = solve(data, expr)
    assert type(answer) is int
    assert answer == 257 * 511 * m ** 3 * (m + 1) * (1000 - m)


def random_case(seed, expr):
    rng = Random(seed)
    boundary = (-1_000_000, -1000, -1, 0, 1, 999, 1000, 1001, 1_000_000)

    def table(length):
        rows = []
        for _ in range(length):
            if rows and rng.randrange(3) == 0:
                rows.append(rng.choice(rows))
            else:
                rows.append(tuple(rng.choice(boundary) if rng.randrange(2)
                                  else rng.randint(-1_000_000, 1_000_000)
                                  for _ in range(4)))
        rng.shuffle(rows)
        return tuple(rows)

    first, second = rng.sample(range(1, 7), 2)
    tables = [table(first), table(second)]
    if seed % 5 == 0:
        tables.append(table(rng.randrange(1, 4)))
    if seed % 13 == 0:
        tables[rng.randrange(len(tables))] = ()
    verify(tuple(tables), expr)


if __name__ == "__main__":
    spec = spec_from_file_location("irrigation", sys.argv[1])
    application = module_from_spec(spec)
    spec.loader.exec_module(application)
    _, expr = application.generate(1, 1)
    for seed in (1, 2, 17, 101):
        for n in (1, 5, 12, 19):
            tables, formula = application.generate(seed, n)
            assert formula == expr
            verify(tables, formula)
    fixed(expr)
    for seed in range(384):
        random_case(seed, expr)
    print("Passed 16 application cases, fixed checks and 384 randomized comparisons.")
