"""Independent checks using the supplied expression and tiny Cartesian products."""

import importlib.util
import sys
from itertools import product
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    left = evaluate(a, rows)
    right = evaluate(b, rows)
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    assert op == "*"
    return left * right


def verify(tables, expr):
    assert prod(max(1, len(t)) for t in tables) <= 1024
    expected = sum(evaluate(expr, rows) for rows in product(*tables))
    actual = solve(tables, expr)
    assert type(actual) is int and actual == expected, (tables, expected, actual)
    return actual


def arbitrary(seed):
    rng = Random(seed)
    limits = (-1000000, -83, -1, 0, 1, 57, 1000000)
    tables = []
    for i in range(4):
        rows = []
        for _ in range(rng.randint(1, 4)):
            if rows and rng.randrange(4) == 0:
                rows.append(rng.choice(rows))
            elif seed % 3 == 0:
                rows.append(tuple(rng.choice(limits) for _ in range(4)))
            elif seed % 3 == 1:
                x, y = rng.randint(-999, 999), rng.randint(-999, 999)
                rows.append((x, -x, y, x * y))
            else:
                rows.append(tuple(rng.randint(-1000000, 1000000) for _ in range(4)))
        rng.shuffle(rows)
        tables.append(tuple(rows))
    if seed % 13 == 0:
        tables[(seed // 13) % 4] = ()
    if seed % 5 == 0:
        tables.append(((1, 2, 3, 4),) * (seed % 3))
    return tuple(tables)


def hand_checks(expr):
    plan = (((2, 3, 4, 7),), ((5, 6, 2, 3),), ((4, 10, 3, 20),), ((2, 50, 5, 10),))
    # Available time is 42,000. Each of two tours needs 208 + 49 + 20.
    assert verify(plan, expr) == 41446
    for i in range(4):
        assert verify(plan[:i] + ((),) + plan[i + 1:], expr) == 0
    assert verify(plan + ((),), expr) == 0
    assert verify(plan + (plan[0] * 3, plan[1] * 2), expr) == 6 * 41446

    # The tour counts sum to zero but their within-wave products survive.
    paired = (((1, 2, 3, 5), (-1, -2, -3, -5)), ((5, 2, 6, 1),),
              ((1, 3, 2, 0),), ((1, 3, 2, 1),))
    assert verify(paired, expr) == -78
    assert verify(tuple(t[::-1] for t in paired), expr) == -78

    # Every choice needs exactly m**5 time units. No enumeration here.
    m = 1000000
    wide = (((m, m, 0, 0),) * 256, ((0, m, m, 0),) * 512,
            ((m, 0, 0, 0),) * 128, ((0, 0, 0, 0),) * 64)
    assert solve(wide, expr) == -(m**5) * 2**30
    assert verify(plan, expr) == 41446


def main():
    spec = importlib.util.spec_from_file_location("workload", sys.argv[1])
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    _, expr = workload.generate(0, 1)
    for seed in (0, 1, 2, 37, 507):
        for n in (1, 2, 4, 7, 9, 12):
            tables, formula = workload.generate(seed, n)
            assert formula == expr
            verify(tables, formula)
    hand_checks(expr)
    for seed in range(360):
        verify(arbitrary(seed), expr)
    print("Passed 30 application cases, 360 independent trials and hand checks.")


if __name__ == "__main__":
    main()
