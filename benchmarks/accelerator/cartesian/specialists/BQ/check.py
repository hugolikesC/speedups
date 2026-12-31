"""Compare the CI specialist with literal evaluation on tiny products."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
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
    return x * y


def compare(tables, expr, expected=None):
    assert prod(max(1, len(t)) for t in tables) <= 4096
    direct = sum(value(expr, choice) for choice in product(*tables))
    if expected is not None:
        assert direct == expected
    # The distance and weight products are symmetric in the two sources.
    swapped = (tables[1], tables[0], *tables[2:])
    for data in (tables, swapped, tuple(tuple(reversed(t)) for t in tables)):
        answer = solve(data, expr)
        assert type(answer) is int and answer == direct, (data, expr, answer, direct)


def examples(expr):
    left = ((2, -1, 3, 4),)
    right = ((-1, 3, 5, 6),)
    compare((left, right), expr, 3075)
    compare((left, right, left * 3, right * 2), expr, 6 * 3075)
    # Check large unused multiplicities by hand without enumerating the product.
    many = (left * 2, right * 3) + (left * 1024,) * 6
    assert solve(many, expr) == 3075 * 6 * 1024**6
    compare((left, (), right), expr, 0)
    compare((left, right, ()), expr, 0)
    compare((left * 3, left * 2), expr, 0)
    compare((((3, 4, 0, 0),), right * 3), expr, 0)
    cancelling = ((1, 2, 7, -3), (1, 2, -7, 3))
    compare((cancelling, right * 3), expr, 0)

    # Both daily weight sums vanish on each side but the cross term survives.
    a = ((0, 0, 1, 2), (1, 0, -1, -2))
    b = ((0, 0, 1, 2), (2, 0, -1, -2))
    compare((a, b), expr, -52)

    m = 1_000_000
    a, b = ((m, -m, m, -m),) * 2, ((-m, m, -m, m),) * 3
    compare((a, b), expr, -336 * m**4)


def random_table(rng, size):
    rows = []
    for _ in range(size):
        if rows and rng.randrange(4) == 0:
            rows.append(rng.choice(rows))
        else:
            rows.append(tuple(
                rng.choice((-1_000_000, 1_000_000, 0, rng.randint(-50, 50)))
                for _ in range(4)
            ))
    return tuple(rows)


def check(path):
    spec = spec_from_file_location("collection_workload", path)
    workload = module_from_spec(spec)
    spec.loader.exec_module(workload)
    _, expr = workload.generate(1, 1)
    for seed in (1, 2, 3):
        for size in (1, 2, 7, 8, 9, 25, 64):
            tables, tree = workload.generate(seed, size)
            assert tree == expr
            compare(tables, tree)
    examples(expr)
    for seed in range(240):
        rng = Random(seed)
        sizes = [rng.randint(1, 6), rng.randint(1, 6)]
        sizes.extend(rng.randint(1, 3) for _ in range(rng.randrange(4)))
        if seed % 13 == 0:
            sizes[rng.randrange(len(sizes))] = 0
        tables = tuple(random_table(rng, size) for size in sizes)
        compare(tables, expr)
        # Also check other integer day multipliers with the same schema.
        _, p, q = expr[2]
        periods = ("+", ("*", rng.randint(-7, 7), p[2]), ("*", rng.randint(-7, 7), q[2]))
        compare(tables, ("*", expr[1], periods))


if __name__ == "__main__":
    check(sys.argv[1])
    print("Application, hand cases and 240 independent trials passed.")
