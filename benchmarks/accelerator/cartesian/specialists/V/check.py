"""Compare the AS specialist with direct interpretation on tiny products."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def evaluate(expr, choice):
    if type(expr) is int:
        return expr
    op, x, y = expr
    if op == "col":
        return choice[x][y]
    a = evaluate(x, choice)
    b = evaluate(y, choice)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    assert op == "*"
    return a * b


def check(tables, expr, hand=None):
    assert len(tables) == 4 and prod(max(1, len(t)) for t in tables) <= 3000
    expected = sum(evaluate(expr, rows) for rows in product(*tables))
    if hand is not None:
        assert expected == hand
    actual = solve(tables, expr)
    assert type(actual) is int and actual == expected, (tables, actual, expected)
    orders, faces, backs, padding = tables
    assert solve((orders, backs, faces, padding), expr) == expected


def examples(expr):
    # Even zero-piece orders pay both setup fees once per combination.
    setup = (
        ((10, 20, 1, 0), (-3, 2, -1, 0)),
        ((5, 1, 2, 3), (0, 0, 0, -1)),
        ((9, -1, 5, 4),),
        ((7, 1, 2, 0),) * 3,
    )
    check(setup, expr, 60_000_000)
    for i in range(4):
        check(setup[:i] + ((),) + setup[i + 1:], expr, 0)

    # Single-axis trims, one negative, and a negative cutting credit.
    check((
        ((7, 11, 2, 3),),
        ((5, 0, -2, 0),),
        ((2, 3, 0, 0),),
        ((7, 1, 2, -1),),
    ), expr, -2_779_710)
    m = 1_000_000
    blank = ((0, 0, 0, 0),)
    check((((m, m, m, m),), ((m, m, m, 0),), blank, blank), expr, 25 * m**4)


def random_tables(seed):
    rng = Random(seed)
    size = rng.randint(1, 4)
    lengths = (size, 5 - size, rng.randint(1, 4), rng.randint(1, 4))
    tables = []
    for i, length in enumerate(lengths):
        if seed % 11 == 0 and i == (seed // 11) % 4:
            tables.append(())
            continue
        rows = []
        for _ in range(length):
            if rows and rng.randrange(4) == 0:
                rows.append(rng.choice(rows))
            elif seed % 3 == 0:
                rows.append(tuple(rng.randint(-1000000, 1000000) for _ in range(4)))
            elif seed % 3 == 1:
                values = (-1000000, -17, -1, 0, 0, 2, 1000000)
                rows.append(tuple(rng.choice(values) for _ in range(4)))
            else:
                x, y = rng.randint(-10, 10), rng.randint(-10, 10)
                rows.append((x, y, -x, x - y))
        rng.shuffle(rows)
        tables.append(tuple(rows))
    return tuple(tables)


def main():
    spec = spec_from_file_location("linen_application", sys.argv[1])
    application = module_from_spec(spec)
    spec.loader.exec_module(application)
    _, formula = application.generate(0, 1)
    for seed in (7, 31, 250, 9101):
        for n in (1, 4, 9, 17):
            tables, expr = application.generate(seed, n)
            assert expr == formula
            check(tables, expr)
    examples(formula)
    for seed in range(256):
        check(random_tables(seed), formula)
    print("16 application cases, hand examples and 256 random comparisons passed")


if __name__ == "__main__":
    main()
