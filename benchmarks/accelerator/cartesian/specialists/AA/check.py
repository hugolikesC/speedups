"""Tiny independent Cartesian comparisons for the railway kit schema."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import prod
from pathlib import Path
from random import Random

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


def check(tables, expr, known=None):
    assert len(tables) == 4 and prod(map(len, tables)) <= 1024
    expected = sum(evaluate(expr, rows) for rows in product(*tables))
    if known is not None:
        assert expected == known, (expected, known)
    actual = solve(tables, expr)
    assert type(actual) is int and actual == expected, (tables, actual, expected)


def application(path):
    spec = spec_from_file_location("railway_catalogue", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    _, formula = module.generate(0, 1)
    for seed in (1, 6, 24, 83):
        for n in (1, 2, 6, 11):
            tables, expr = module.generate(seed, n)
            assert expr == formula
            check(tables, expr)
    return formula


def examples(expr):
    base = ((1, 2, 3, 4),)
    packs = ((2, 3, 4, 5),)
    lots = ((10, 20, 30, 40),)
    orders = ((2, 3, 1, 4),)
    tables = base, packs, lots, orders
    check(tables, expr, 8400)
    for i in range(4):
        check(tables[:i] + ((),) + tables[i + 1:], expr, 0)

    # Each branch retains the other table's multiplicity when its
    # contribution is the only one left after cancellation.
    check((base, packs * 3, lots, ((2, 3, 1, -6),)), expr, 5400)
    check((base * 2, packs, lots, orders + ((-3, 2, -1, 0),)), expr, 21120)
    check((base, packs, lots, orders + ((-2, 3, 1, -4),)), expr, 0)
    check((base, packs, lots + ((-10, -20, -30, -40),), orders), expr, 0)
    check((base, packs, ((0, 4, 0, 0),), orders), expr, 48)

    # Marginal column sums vanish while the within-row products survive.
    paired = ((2, 5, 1, 3), (-2, -5, -1, -3))
    check((base * 3, paired, lots, ((0, 4, 7, 2),)), expr, 1560)
    paired = ((4, 3, 2, 1), (-4, -3, -2, -1))
    check((base, packs, lots, paired), expr, 7200)

    v = 1_000_000
    check((((v, v, v, v),),) * 4, expr, 4 * v**4 + (v**3 + v) * (2 * v**3 + 4 * v**2))


def random_trials(expr):
    for seed in range(240):
        rng = Random(seed)
        sizes = [rng.randint(1, 5) for _ in range(4)]
        if len(set(sizes)) == 1:
            sizes[0] = sizes[0] % 5 + 1
        if seed % 12 == 0:
            sizes[(seed // 12) % 4] = 0
        tables = []
        for size in sizes:
            rows = []
            for _ in range(size):
                if rows and rng.randrange(4) == 0:
                    row = rng.choice(rows)
                elif seed % 3:
                    row = tuple(rng.randint(-1_000_000, 1_000_000) for _ in range(4))
                else:
                    row = tuple(rng.choice((-1_000_000, -2, 0, 1, 1_000_000)) for _ in range(4))
                rows.append(row)
            rng.shuffle(rows)
            tables.append(tuple(rows))
        check(tuple(tables), expr)


if __name__ == "__main__":
    formula = application(sys.argv[1])
    examples(formula)
    random_trials(formula)
    print("16 application inputs, hand checks and 240 randomized comparisons passed.")
