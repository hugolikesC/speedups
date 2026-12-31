"""Use D's expression tree as an independent per-combination reference."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import prod
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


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
    assert op == "*"
    return x * y


def compare(tables, expr):
    assert prod(map(len, tables)) <= 4096
    expected = sum(evaluate(expr, rows) for rows in product(*tables))
    actual = solve(tables, expr)
    assert type(actual) is int and actual == expected, (tables, expected, actual)
    return actual


def samples(seed):
    rng = Random(seed)
    pool = (-1000000, -13, -1, 0, 0, 1, 11, 1000000)
    tables = []
    for i in range(3 + seed % 3):
        rows = []
        for _ in range(rng.randint(1, 4)):
            if rows and rng.randrange(4) == 0:
                row = rng.choice(rows)
            elif seed % 2:
                row = tuple(rng.choice(pool) for _ in range(4))
            else:
                row = tuple(rng.randint(-1000000, 1000000) for _ in range(4))
            rows.append(row)
        rng.shuffle(rows)
        tables.append(tuple(rows))
    if seed % 13 == 0:
        tables[rng.randrange(len(tables))] = ()
    return tuple(tables)


def hand_checks(expr):
    house = ((3, 2, 4, 5),)
    package = ((2, 3, 5, 7),)
    cold = ((20, 10, 15, 2),)
    assert compare((house, package, cold), expr) == 2720
    assert compare((house, package, cold, house * 3), expr) == 8160
    for i in range(4):
        tables = [house, package, cold, house]
        tables[i] = ()
        assert compare(tuple(tables), expr) == 0

    # Air cancels while the ground term survives.
    mixed = cold + ((20, 30, 14, 2),)
    assert compare((house, package, mixed), expr) == 924
    opposite = cold + ((20, 10, 15, -2),)
    assert compare((house, package, opposite), expr) == 0
    assert compare((house, ((0, 0, 5, -10),), cold), expr) == 0
    assert compare((house, ((0, 0, 5, -9),), cold), expr) == 60

    # Every column sums to zero, while products within a row survive.
    paired = ((2, 3, 4, -5), (-2, -3, -4, 5))
    assert compare((paired, package, cold), expr) == 5240

    # One combination contributes 2 * m**5, with no need to enumerate.
    m = 1000000
    large = (
        ((m, m, 0, 0),) * 4096,
        ((0, 0, m, -m),) * 2048,
        ((m, -m, m, m),) * 1024,
    )
    assert solve(large, expr) == 2 * m**5 * prod(map(len, large))


def main(path):
    spec = spec_from_file_location("conduction_workload", path)
    workload = module_from_spec(spec)
    spec.loader.exec_module(workload)
    _, expr = workload.generate(1, 1)
    for seed in (1, 2, 7, 31, 94):
        for size in (1, 2, 4, 6):
            tables, application_expr = workload.generate(seed, size)
            assert application_expr == expr
            compare(tables, application_expr)
    for seed in range(480):
        compare(samples(seed), expr)
    hand_checks(expr)
    print("20 supplied cases, 480 randomized cases and all hand checks passed.")


if __name__ == "__main__":
    main(sys.argv[1])
