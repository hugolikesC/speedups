"""Compare against literal evaluation of the supplied expression on tiny pairs."""

import random
import sys
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def evaluate(node, choice):
    if type(node) is int:
        return node
    op, a, b = node
    if op == "col":
        return choice[a][b]
    lhs = evaluate(a, choice)
    rhs = evaluate(b, choice)
    if op == "+":
        return lhs + rhs
    if op == "-":
        return lhs - rhs
    return lhs * rhs


def verify(tables, expr, expected=None):
    if expected is None:
        assert prod(map(len, tables)) <= 2048
        expected = sum(evaluate(expr, choice) for choice in product(*tables))
    answer = solve(tables, expr)
    assert type(answer) is int and answer == expected, (answer, expected)


def examples(expr):
    top = 1_000_000
    aligned = ((600000, 80000, 7, -7),)
    origin = ((0, 0, 0, 0),)
    verify((aligned, origin), expr, 0)
    verify(((), origin), expr, 0)
    verify((aligned, (), origin), expr, 0)
    verify((origin, origin, ()), expr, 0)
    verify((origin, origin, origin * 7), expr, 7 * (600000**2 + 80000**2))

    # Only the pairing of the last two columns changes.
    flat = ((0, 0, top, -top), (0, 0, -top, top))
    raised = ((0, 0, top, top), (0, 0, -top, -top))
    verify((aligned, flat), expr, 0)
    verify((aligned, raised), expr, 8 * top**2)
    verify((aligned * 32, raised * 17), expr, 32 * 17 * 8 * top**2)

    # Closed form beyond 64 bits, with opposite vertical extremes.
    tray = ((top, -top, top, top),) * 1024
    rack = ((top, top, -top, -top),) * 1024
    single = 1_400_000**2 + 2_080_000**2 + 4_000_000**2
    verify((tray, rack), expr, single * 1024**2)

    try:
        solve((origin, origin), ("+", expr, 1))
    except ValueError:
        pass
    else:
        raise AssertionError("Accepted a different expression")


def random_table(rng, size):
    rows = []
    for _ in range(size):
        if rows and rng.randrange(3) == 0:
            rows.append(rng.choice(rows))
            continue
        values = [rng.randint(-1_000_000, 1_000_000) for _ in range(4)]
        if rng.randrange(2):
            values[3] = rng.choice((-1, 1)) * values[2]
        rows.append(tuple(values))
    rng.shuffle(rows)
    return tuple(rows)


def main(path):
    spec = spec_from_file_location("fixture_workload", path)
    application = module_from_spec(spec)
    spec.loader.exec_module(application)
    for seed in (0, 1, 19, 271):
        for n in (1, 3, 9, 31, 32, 33):
            tables, expr = application.generate(seed, n)
            verify(tables, expr)
    examples(expr)

    for seed in range(320):
        rng = random.Random(seed)
        sizes = [rng.randint(1, 6), rng.randint(1, 6)]
        if seed % 3 == 0:
            sizes[seed % 2] = rng.choice((31, 32, 33, 60))
        if seed % 5 == 0:
            sizes.append(rng.randint(1, 4))
        if seed % 13 == 0:
            sizes[rng.randrange(len(sizes))] = 0
        verify(tuple(random_table(rng, size) for size in sizes), expr)
    print("24 application cases, targeted checks and 320 random trials passed.")


if __name__ == "__main__":
    main(sys.argv[1])
