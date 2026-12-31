"""Compare against an interpreter of the application's supplied expression."""

import importlib.util
from itertools import product
from math import prod
from operator import add, mul, sub
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


OPERATORS = {"+": add, "-": sub, "*": mul}


def value(expr, chosen):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return chosen[a][b]
    return OPERATORS[op](value(a, chosen), value(b, chosen))


def compare(tables, expr):
    assert prod(map(len, tables)) <= 4096
    expected = sum(value(expr, rows) for rows in product(*tables))
    result = solve(tables, expr)
    assert type(result) is int and result == expected, (tables, result, expected)
    reverse = tuple(tuple(reversed(table)) for table in tables)
    assert solve(reverse, expr) == expected
    return result


def hand_checks(expr):
    inventory = ((5, 2, 3, 1),)
    quotes = ((2, 3, 7, 1),)
    ordinary = (inventory, ((1, 4, 3, -5),), quotes)
    assert compare(ordinary, expr) == 1495
    assert compare((inventory, ((1, -1, 1, -1),), quotes), expr) == 1404
    assert compare((inventory, ((3, 3, 20, -20),), quotes), expr) == 1500
    windows = ((-1, 0, 1, -2), (1, 0, 1, 0))
    assert compare((inventory, windows, quotes), expr) == 3018
    assert compare(ordinary + (inventory * 3, quotes * 2), expr) == 8970
    for i in range(4):
        with_unused = ordinary + (inventory,)
        assert compare(with_unused[:i] + ((),) + with_unused[i+1:], expr) == 0

    x = 1_000_000
    rows = ((x, -x, -x, -x), (x, -x, x, -x), (x, x, x, x))
    lengths = (251, 510, 1024)
    large = tuple((row,) * count for row, count in zip(rows, lengths))
    expected = value(expr, rows) * prod(lengths)
    assert abs(expected) > 2**63 and solve(large, expr) == expected


def random_tables(seed):
    rng = Random(seed)
    choices = (-1_000_000, -100, -1, 0, 1, 99, 1_000_000)
    sources = []
    for t in range(3 + seed % 3):
        count = 1 + (seed + t) % 4
        rows = []
        for _ in range(count):
            if rows and rng.randrange(3) == 0:
                rows.append(rng.choice(rows))
            else:
                rows.append(tuple(
                    rng.choice(choices) if rng.randrange(2) else rng.randint(-1_000_000, 1_000_000)
                    for _ in range(4)
                ))
        rng.shuffle(rows)
        sources.append(tuple(rows))
    if seed % 13 == 0:
        sources[rng.randrange(len(sources))] = ()
    return tuple(sources)


def main(path):
    spec = importlib.util.spec_from_file_location("exposure_workload", path)
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    _, expr = app.generate(0, 1)
    for seed in (1, 2, 11, 73):
        for size in (1, 2, 5, 9, 13):
            tables, formula = app.generate(seed, size)
            assert formula == expr
            compare(tables, formula)
    hand_checks(expr)
    for seed in range(256):
        compare(random_tables(seed), expr)
    print("Passed 20 application cases, 256 random cases and hand checks")


if __name__ == "__main__":
    main(sys.argv[1])
