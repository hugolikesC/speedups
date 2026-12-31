"""Compare the specialist with a direct interpreter of the supplied formula."""

import importlib.util
import sys
from itertools import product
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def evaluate(node, rows):
    if type(node) is int:
        return node
    op, left, right = node
    if op == "col":
        return rows[left][right]
    a, b = evaluate(left, rows), evaluate(right, rows)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    assert op == "*"
    return a * b


def compare(tables, expr, expected=None):
    assert prod(map(len, tables)) <= 4096
    direct = sum(evaluate(expr, rows) for rows in product(*tables))
    if expected is not None:
        assert direct == expected
    got = solve(tables, expr)
    assert type(got) is int and got == direct, (tables, direct, got)


def examples(expr):
    unit = (1, 1, 0, 0)
    zero = (0, 0, 0, 0)
    black = (0, 1, 0, 0)
    body = (0, 0, 1, 0)

    # Zero mean width, nonzero mean area.
    compare(((unit, (-1, -1, 0, 0)), (body,), (unit,), (black,)), expr, 2)
    # Black coverage sums to zero but its product with reserved height does not.
    compare((((2, 3, 0, 0),), ((1, 0, 1, 2), (0, 0, -1, 0)),
             (unit,), (black,)), expr, -6)
    # Opposite settings cancel in isolation, yet each prints six units of ink.
    paired = ((3, 0, 2, 0), (-3, 0, -2, 0))
    compare(((unit,), (unit,), (zero, zero), paired), expr, 24)

    # Even when no area is printed, each row choice contributes a purge.
    tables = ((zero,) * 2, (unit,) * 3, (unit,) * 4, ((1, 1, 2, 3), (1, 1, 3, -1)))
    compare(tables, expr, 48_000_000)
    for i in range(4):
        compare(tables[:i] + ((),) + tables[i + 1:], expr, 0)

    row = (1_000_000,) * 4
    expected = evaluate(expr, (row,) * 4) * 1024**4
    assert solve(((row,) * 1024,) * 4, expr) == expected
    try:
        solve(tables, ("+", expr, 1))
    except ValueError:
        pass
    else:
        raise AssertionError("unexpected formula accepted")


def random_tables(seed):
    rng = Random(seed)
    tables = []
    for i in range(4):
        rows = []
        for _ in range(rng.randint(1, 4)):
            if rows and rng.randrange(4) == 0:
                rows.append(rng.choice(rows))
            elif seed % 2:
                rows.append(tuple(rng.randint(-1_000_000, 1_000_000) for _ in range(4)))
            else:
                rows.append(tuple(rng.choice((-1_000_000, -2, -1, 0, 1, 1_000_000))
                                  for _ in range(4)))
        rng.shuffle(rows)
        tables.append(tuple(rows))
    if seed % 17 == 0:
        tables[rng.randrange(4)] = ()
    return tuple(tables)


if __name__ == "__main__":
    spec = importlib.util.spec_from_file_location("food_labels", sys.argv[1])
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    for seed in range(6):
        for n in (1, 3, 8, 12):
            compare(*workload.generate(seed, n))
    tables, expr = workload.generate(37, 16)
    compare(tables, expr)
    examples(expr)
    for seed in range(320):
        compare(random_tables(seed), expr)
    print("Passed 25 workload cases, 320 random comparisons and hand checks")
