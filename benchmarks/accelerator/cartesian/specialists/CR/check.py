"""Check the fixed expression against direct evaluation on tiny products."""

import importlib.util
import sys
from itertools import product
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def value(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    x, y = value(a, rows), value(b, rows)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def compare(tables, expr):
    assert prod(max(1, len(t)) for t in tables) <= 4096
    expected = sum(value(expr, rows) for rows in product(*tables))
    result = solve(tables, expr)
    assert type(result) is int and result == expected, (tables, result, expected)


def hand_checks(expr):
    sample = (
        ((1, 2, 3, 4),),
        ((5, 6, 7, 8),),
        ((1, 2, 3, 4),),
        ((9, 10, 11, 12),),
    )
    assert solve(sample, expr) == 19_402
    assert solve(sample + (sample[0] * 7,), expr) == 7 * 19_402
    for i in range(4):
        assert solve(sample[:i] + ((),) + sample[i + 1:], expr) == 0
    assert solve(sample + ((),), expr) == 0

    # One cubic millimetre remains to subtract after two large volumes cancel.
    zero = ((0, 0, 0, 0),)
    big = ((1_000_000,) * 4,)
    unit = ((1, 1, 1, 1),)
    assert solve((big, zero, unit, zero), expr) == -1

    # Marginal sums can vanish even when the relevant products do not.
    tops = ((2, 0, 3, 0), (-2, 0, -3, 0))
    assert solve((tops, zero, zero, ((0, 1, 0, 0),)), expr) == 24
    pads = ((1, 2, 0, 3), (-1, 2, 0, -3))
    assert solve((zero, zero, zero, pads), expr) == 48

    # The signed kit alone contributes 10**24 on each choice.
    kit = ((-1_000_000, 1_000_000, 1_000_000, 1_000_000),)
    tables = (zero * 512, zero * 256, kit * 128, zero * 64)
    assert solve(tables, expr) == (1 << 30) * 10**24


def random_cases(expr):
    for seed in range(240):
        rng = Random(seed)
        sizes = [1 + seed % 2, 2, 3, 4]
        rng.shuffle(sizes)
        if seed % 3 == 0:
            sizes.append(rng.randint(1, 3))
        if seed % 13 == 0:
            sizes[rng.randrange(len(sizes))] = 0
        tables = []
        for size in sizes:
            rows = []
            for _ in range(size):
                if rows and rng.randrange(4) == 0:
                    rows.append(rows[0])
                else:
                    x = rng.randint(-1_000_000, 1_000_000)
                    if rng.randrange(3) == 0:
                        rows.append((x, -x, x, 0))
                    else:
                        choices = (-1_000_000, -1, 0, 1, 1_000_000, x)
                        rows.append(tuple(rng.choice(choices) for _ in range(4)))
            rng.shuffle(rows)
            tables.append(tuple(rows))
        compare(tuple(tables), expr)


def check(path):
    spec = importlib.util.spec_from_file_location("desk_workload", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    _, fixed = module.generate(0, 1)
    for seed in (0, 1, 17, 222):
        for n in (1, 3, 5, 8):
            tables, expr = module.generate(seed, n)
            assert expr == fixed and len(tables) == 4
            compare(tables, expr)
    hand_checks(fixed)
    random_cases(fixed)


if __name__ == "__main__":
    check(sys.argv[1])
