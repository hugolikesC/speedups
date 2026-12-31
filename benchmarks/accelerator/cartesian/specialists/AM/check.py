"""Verify the specialization against the supplied expression on tiny products."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import prod
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    x, y = evaluate(a, rows), evaluate(b, rows)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def verify(tables, expr, expected=None):
    assert prod(max(1, len(t)) for t in tables) <= 4096
    reference = sum(evaluate(expr, rows) for rows in product(*tables))
    if expected is not None:
        assert reference == expected
    result = solve(tables, expr)
    assert type(result) is int and result == reference, (tables, result, reference)
    assert solve(tuple(t[::-1] for t in tables), expr) == reference
    return result


def examples(expr):
    # Swapping batch counts preserves both column sums but changes their products.
    axes = (((2, 0, 8, -3),), ((1, 2, 4, 6),), ((1, 0, 0, 2),))
    a = ((1, 0, 4, 7), (4, 0, 1, 3))
    b = ((1, 0, 1, 7), (4, 0, 4, 3))
    verify((a, *axes), expr, 68)
    verify((b, *axes), expr, 167)
    verify((a * 3, *axes, b), expr, 68 * 3 * 2)
    for i in range(5):
        case = (a, *axes, b)
        verify(case[:i] + ((),) + case[i + 1:], expr, 0)

    # Identical run/input and intermediate/output dimensions per combination.
    equal = (((2, 1, 2, 1),), ((5, 1, 0, 0),), ((4, 0, 7, 3),), ((-1, 5, 3, 0),))
    verify(equal, expr, 0)
    m = 1_000_000
    wide = (((-m, -m, m, 0),), ((m, m, 0, 0),), ((-m, -m, m, m),), ((m, 0, 0, 0),))
    assert abs(verify(wide, expr)) > 2**63


def variant(seed):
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
                rows.append(tuple(rng.choice((-1_000_000, -3, -1, 0, 1, 2, 1_000_000))
                                  for _ in range(4)))
        rng.shuffle(rows)
        tables.append(tuple(rows))
    if seed % 7 == 0:
        for _ in range(rng.randint(1, 4)):
            tables.append(tables[rng.randrange(4)][:2])
    if seed % 19 == 0:
        tables[rng.randrange(len(tables))] = ()
    return tuple(tables)


def check(path):
    spec = spec_from_file_location("calibration_workload", path)
    workload = module_from_spec(spec)
    spec.loader.exec_module(workload)
    _, expr = workload.generate(1, 1)
    for seed in (1, 2, 31):
        for n in (1, 2, 4, 6):
            tables, actual = workload.generate(seed, n)
            assert len(tables) == 4 and actual == expr
            verify(tables, actual)
    examples(expr)
    for seed in range(320):
        verify(variant(seed), expr)
    print("12 application cases, hand checks and 320 random comparisons passed.")


if __name__ == "__main__":
    check(sys.argv[1])
