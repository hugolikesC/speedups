"""Exercise the fixed schema against a literal interpreter on small products."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def interpret(expr, rows):
    if type(expr) is int:
        return expr
    op, x, y = expr
    if op == "col":
        return rows[x][y]
    left = interpret(x, rows)
    right = interpret(y, rows)
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    assert op == "*"
    return left * right


def verify(tables, expr, hand=None):
    assert prod(max(1, len(t)) for t in tables) <= 4096
    expected = sum(interpret(expr, rows) for rows in product(*tables))
    if hand is not None:
        assert expected == hand
    actual = solve(tables, expr)
    assert type(actual) is int and actual == expected, (tables, actual, expected)
    assert solve(tuple(t[::-1] for t in tables), expr) == expected


def random_tables(seed):
    rng = Random(seed)
    fields = (-1_000_000, -999_999, -2, -1, 0, 1, 3, 1_000_000)
    tables = []
    extra = rng.randint(1, 4) if seed % 6 == 0 else 0
    for i in range(4 + extra):
        rows = []
        for _ in range(rng.randint(1, 3 if i < 4 else 2)):
            if rows and rng.randrange(4) == 0:
                rows.append(rng.choice(rows))
            elif seed % 2:
                rows.append(tuple(rng.choice(fields) for _ in range(4)))
            else:
                rows.append(tuple(rng.randint(-1_000_000, 1_000_000) for _ in range(4)))
        tables.append(tuple(rows))
    if seed % 13 == 0:
        tables[rng.randrange(len(tables))] = ()
    return tuple(tables)


def controls(expr):
    # Both duration and camera count sum to zero, but their products sum to 24.
    # The copy counts cancel too, leaving a nonzero frame header contribution.
    base = (
        ((3, 0, 0, 4), (-3, 0, 0, -4)),
        ((2, 5, 3, 1),),
        ((1, 9, 1, 10),),
        ((5, 0, 0, 1), (0, 0, 0, -1)),
    )
    verify(base, expr, 24 * 3 * 5)
    verify(base + (((0, 0, 0, 0),) * 3,), expr, 1080)
    verify(base[:3] + (((5, 1, 9, 2), (5, 1, 9, -2)),), expr, 0)
    verify(base[:3] + (((5, 1, 9, 2), (5, 1, 8, -2)),), expr, 4)
    for i in range(5):
        verify(base[:i] + ((),) + base[i + 1:], expr, 0)

    # Zero recording time still leaves the clip, sound and manifest headers.
    headers = (((5, -2, -3, 2),), ((8, 3, 30, 6),),
               ((6, 3, 2, 7),), ((2, 11, 13, -1),))
    verify(headers, expr, -(2 * 11 + 7 + 13))

    # One extreme combination, then its closed-form multiplicity.
    row = (1_000_000,) * 4
    lengths = (513, 257, 129, 65)
    tables = tuple((row,) * size for size in lengths)
    one = interpret(expr, (row,) * 4)
    assert solve(tables, expr) == one * prod(lengths)


def main():
    spec = spec_from_file_location("storage_workload", sys.argv[1])
    workload = module_from_spec(spec)
    spec.loader.exec_module(workload)
    _, schema = workload.generate(0, 1)
    for seed in (1, 5, 19, 83):
        for n in (1, 3, 7, 13, 24):
            tables, expr = workload.generate(seed, n)
            assert len(tables) == 4 and expr == schema
            verify(tables, expr)
    for seed in range(320):
        verify(random_tables(seed), schema)
    controls(schema)
    print("Passed 20 workload cases, 320 random cases and explicit controls.")


if __name__ == "__main__":
    main()
