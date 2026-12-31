"""Cross-check the fixture formula against direct evaluation on small inventories."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import prod
from operator import add, mul, sub
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def reference(tables, expr):
    assert prod(max(1, len(rows)) for rows in tables) <= 4096
    operations = {"+": add, "-": sub, "*": mul}

    def value(node, rows):
        if type(node) is int:
            return node
        op, a, b = node
        if op == "col":
            return rows[a][b]
        return operations[op](value(a, rows), value(b, rows))

    return sum(value(expr, rows) for rows in product(*tables))


def verify(tables, expr, known=None):
    expected = reference(tables, expr)
    if known is not None:
        assert known == expected
    actual = solve(tables, expr)
    assert type(actual) is int and actual == expected, (actual, expected)


def application(path):
    spec = spec_from_file_location("fixture_workload", path)
    workload = module_from_spec(spec)
    spec.loader.exec_module(workload)
    formula = None
    for seed in (0, 12, -5, 73, 219):
        for n in (1, 2, 4, 7):
            tables, expr = workload.generate(seed, n)
            if formula is None:
                formula = expr
            assert formula == expr and len(tables) == 4
            verify(tables, expr)
    return formula


def hand_cases(expr):
    zeros = ((0, 0, 0, 0),)
    signed = ((1, 0, 0, 0), (-1, 0, 0, 0))
    verify((signed, signed, zeros, zeros), expr, 8)
    verify((zeros, zeros, zeros, ((1, -2, 3, -4),)), expr, 30)
    exact = (((6, 3, 4, 7),), ((1, 2, 3, 4),), ((4, 2, 1, 3),), ((1, -1, 0, 0),))
    verify(exact, expr, 0)
    for i in range(4):
        verify(exact[:i] + ((),) + exact[i + 1:], expr, 0)

    # Every corner misses by four million. Avoid enumerating the assemblies.
    sizes = (61, 65, 67, 71)
    tables = tuple((((-1_000_000 if i == 0 else 1_000_000),) * 4,) * size
                   for i, size in enumerate(sizes))
    expected = prod(sizes) * 4 * 4_000_000**2
    assert expected > 2**64
    actual = solve(tables, expr)
    assert type(actual) is int and actual == expected


def arbitrary(expr):
    unequal = duplicates = empty = 0
    for seed in range(256):
        rng = Random(seed)
        tables = []
        for i in range(4):
            rows = []
            for _ in range(rng.randint(1, 4)):
                if seed % 3 == 0:
                    row = tuple(rng.randint(-1_000_000, 1_000_000) for _ in range(4))
                elif seed % 3 == 1:
                    row = tuple(rng.choice((-1_000_000, -1, 0, 1, 1_000_000)) for _ in range(4))
                else:
                    x = rng.randint(-500_000, 500_000)
                    row = (x, -x, 2 * x, 0)
                rows.append(row)
            if len(rows) > 1 and (seed + i) % 3 == 0:
                rows[-1] = rows[0]
            rng.shuffle(rows)
            tables.append(tuple(rows))
        if seed % 13 == 0:
            tables[(seed // 13) % 4] = ()
        tables = tuple(tables)
        if not all(tables):
            empty += 1
        elif len(set(map(len, tables))) > 1:
            unequal += 1
        if any(len(set(rows)) < len(rows) for rows in tables):
            duplicates += 1
        verify(tables, expr)
    assert unequal >= 140 and empty >= 4 and duplicates >= 40


if __name__ == "__main__":
    formula = application(sys.argv[1])
    hand_cases(formula)
    arbitrary(formula)
    print("20 application cases, hand checks and 256 randomized comparisons passed")
