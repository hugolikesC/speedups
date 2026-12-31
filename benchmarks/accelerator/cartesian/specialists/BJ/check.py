"""Compare BU's specialist with the original expression on tiny Cartesian products."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def value(expr, choice):
    if type(expr) is int:
        return expr
    op, left, right = expr
    if op == "col":
        return choice[left][right]
    a = value(left, choice)
    b = value(right, choice)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    assert op == "*"
    return a * b


def compare(tables, expr):
    assert prod(map(len, tables)) <= 4096
    expected = sum(value(expr, rows) for rows in product(*tables))
    answer = solve(tables, expr)
    assert type(answer) is int and answer == expected, (tables, answer, expected)
    assert solve(tuple(table[::-1] for table in tables), expr) == expected
    return answer


def varied(seed):
    rng = Random(seed)
    values = (-1_000_000, -177, -1, 0, 1, 89, 1_000_000)
    tables = []
    for i in range(6 + seed % 3):
        length = rng.randint(1, 3 if i < 6 else 2)
        rows = []
        for _ in range(length):
            if rows and rng.randrange(4) == 0:
                rows.append(rows[0])
            elif rng.randrange(2):
                rows.append(tuple(rng.choice(values) for _ in range(4)))
            else:
                rows.append(tuple(rng.randint(-1_000_000, 1_000_000) for _ in range(4)))
        tables.append(tuple(rows))
    if seed % 17 == 0:
        tables[rng.randrange(len(tables))] = ()
    return tuple(tables)


def hand_checks(expr):
    dark = ((0, 0, 0, 0),)
    end = ((100, 0, 0, 0),)
    package = ((2, 3, 5, -1),)
    fade = (dark, end, package, dark, dark, dark)
    assert compare(fade, expr) == 31_000_000
    assert compare(fade + (dark * 3, dark * 2), expr) == 186_000_000

    # Both column sums vanish. Each row's count times idle power is positive.
    paired = ((1, 5, 0, 0), (-1, -5, 0, 0))
    assert compare((dark, dark, paired, dark, dark, dark), expr) == 30_000_000
    # The cross term uses all six pairs of endpoints, including the duplicate.
    opening = ((-1, 0, 0, 0), (3, 0, 0, 0))
    closing = ((2, 0, 0, 0), (2, 0, 0, 0), (-3, 0, 0, 0))
    curve = ((1, 0, 0, 1),)
    assert compare((opening, closing, curve, dark, dark, dark), expr) == 6600
    for i in range(6):
        assert compare(fade[:i] + ((),) + fade[i + 1:], expr) == 0

    # Replication scales every possible choice without enumerating the large case.
    large = ((1_000_000, -1_000_000, 1_000_000, 1_000_000),)
    one = compare((large,) * 6, expr)
    assert solve((large * 32,) * 6, expr) == one * 32**6


def check(path):
    spec = spec_from_file_location("bu_workload", path)
    app = module_from_spec(spec)
    spec.loader.exec_module(app)
    _, fixed = app.generate(1, 1)
    for seed in (1, 2, 19, 84):
        for n in (1, 4, 13, 17):
            tables, expr = app.generate(seed, n)
            assert expr == fixed
            compare(tables, expr)
    hand_checks(fixed)
    for seed in range(240):
        compare(varied(seed), fixed)


if __name__ == "__main__":
    check(sys.argv[1])
    print("16 application cases, 240 randomized comparisons and hand checks passed")
