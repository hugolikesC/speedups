"""Bounded exhaustive checks of BJ's specialized shipping sum."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import prod
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def evaluate(node, selected):
    if type(node) is int:
        return node
    op, a, b = node
    if op == "col":
        return selected[a][b]
    x = evaluate(a, selected)
    y = evaluate(b, selected)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def check(tables, expr):
    assert prod(map(len, tables)) <= 1024
    expected = sum(evaluate(expr, selected) for selected in product(*tables))
    actual = solve(tables, expr)
    assert type(actual) is int and actual == expected, (actual, expected, tables)
    return actual


def application(path):
    spec = spec_from_file_location("quote_workload", path)
    workload = module_from_spec(spec)
    spec.loader.exec_module(workload)
    fixed = None
    for seed in (1, 2, 19, 71):
        for n in (1, 4, 13, 17, 33):
            tables, expr = workload.generate(seed, n)
            if fixed is None:
                fixed = expr
            assert len(tables) == 3 and expr == fixed
            check(tables, expr)
    return fixed


def random_cases(expr):
    for seed in range(240):
        rng = Random(seed)
        fields = (-1_000_000, -31, -1, 0, 1, 7, 1_000_000)
        sizes = [rng.randrange(1, 6) for _ in range(3)]
        if seed % 13 == 0:
            sizes[seed % 3] = 0
        tables = []
        for size in sizes:
            rows = []
            for i in range(size):
                if i and rng.randrange(4) == 0:
                    rows.append(rng.choice(rows))
                elif seed % 2:
                    rows.append(tuple(rng.choice(fields) for _ in range(4)))
                else:
                    rows.append(tuple(rng.randint(-1_000_000, 1_000_000) for _ in range(4)))
            rng.shuffle(rows)
            tables.append(tuple(rows))
        check(tuple(tables), expr)


def special_cases(expr):
    parcels = ((4, -1, 7, 2), (-4, 1, -3, 2))
    routes = ((5, -4, 2, 3), (2, 9, -1, 2))
    fuels = ((4, 1, 2, 8), (1, 4, 5, 1))
    for index in range(3):
        tables = [parcels, routes, fuels]
        tables[index] = ()
        assert check(tuple(tables), expr) == 0

    # The two loads cancel. Each dispatch fee still occurs four times.
    assert check((parcels, routes, fuels), expr) == 4_000_000
    zero_load = ((2, -2, 7, 2),)
    assert check((zero_load, routes, fuels), expr) == 22_000_000
    one_point = ((2, -1, 0, 0),)
    opposite = ((5, -2, 0, 7), (-5, 2, 0, -3))
    assert check((one_point, opposite, fuels), expr) == 60_000
    # Opposite fuel price differences multiply different consumption rates.
    four_points = ((3, 1, 2, 2),)
    assert check((four_points, ((1, 2, 0, 0),), fuels), expr) == 132

    # Identical physical copies permit a closed form even for 2**48 choices.
    m = 1_000_000
    tables = (
        ((m, m, m, -m),) * 65536,
        ((m, -m, m, m),) * 65536,
        ((m, -m, m, -m),) * 65536,
    )
    expected = (3 * m**2 + 8 * m**4) * (1 << 48)
    actual = solve(tables, expr)
    assert type(actual) is int and actual == expected


if __name__ == "__main__":
    formula = application(sys.argv[1])
    random_cases(formula)
    special_cases(formula)
    print("20 application cases, 240 random cases and hand checks passed")
