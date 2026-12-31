"""Evaluate the supplied expression directly on small products of physical rows."""

import importlib.util
import os
import sys
from itertools import product
from math import prod
from random import Random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from specialist import solve


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    x = evaluate(a, rows)
    y = evaluate(b, rows)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def verify(tables, expr, expected=None):
    assert prod(map(len, tables)) <= 4096
    reference = sum(evaluate(expr, rows) for rows in product(*tables))
    if expected is not None:
        assert reference == expected
    actual = solve(tables, expr)
    assert type(actual) is int and actual == reference, (tables, actual, reference)


def examples(expr):
    booking = (20, 3, 2, 10)
    inventory = (5, 3, 7, 11)
    supplier = (13, 5, 2, 29)
    carrier = (17, 3, 4, 1)
    tables = ((booking,), (inventory,), (supplier,), (carrier,))
    verify(tables, expr, 680)
    verify((((2, 0, 1, 4),),) + tables[1:], expr, 72)
    verify(tables + ((booking,) * 3, (supplier,) * 2), expr, 4080)
    for i in range(4):
        verify(tables[:i] + ((),) + tables[i + 1:], expr, 0)
    verify(tables + ((),), expr, 0)

    zero = ((0, 0, 0, 0),)
    # A unit first-day and extension rate isolates the kit-day product.
    rest = (zero, ((1, 1, 0, 0),), zero)
    verify((((1, 10, 0, 0), (10, 1, 0, 0)),) + rest, expr, 20)
    verify((((1, 1, 0, 0), (10, 10, 0, 0)),) + rest, expr, 101)
    stock = ((4, 2, 3, -1), (1, -2, 5, 4))
    verify((((0, 2, 0, 0),), stock, zero, zero), expr, 16)

    # Independent arithmetic for a large implied product, with no enumeration.
    m = 1_000_000
    large = (((m, m, 0, 0),) * 257, ((m, m, m, m),) * 151, zero * 43, zero * 37)
    answer = solve(large, expr)
    assert type(answer) is int and answer == (2 * m**3 + m**2) * 257 * 151 * 43 * 37


def random_tables(seed):
    rng = Random(seed)
    nt = 4 + (rng.randrange(1, 5) if seed % 9 == 0 else 0)
    empty = rng.randrange(nt) if seed % 13 == 0 else -1
    values = (-1_000_000, -37, -2, -1, 0, 1, 3, 81, 1_000_000)
    tables = []
    for i in range(nt):
        size = 1 if seed % 11 == 0 else rng.randint(1, 4 if i < 4 else 2)
        rows = []
        for _ in range(0 if i == empty else size):
            if rows and rng.randrange(3) == 0:
                rows.append(rng.choice(rows))
            elif rng.randrange(3) == 0:
                u, v = rng.choice(values), rng.choice(values)
                rows.append((u, -u, v, u))
            elif rng.randrange(2):
                rows.append(tuple(rng.choice(values) for _ in range(4)))
            else:
                rows.append(tuple(rng.randint(-1_000_000, 1_000_000) for _ in range(4)))
        rng.shuffle(rows)
        tables.append(tuple(rows))
    return tuple(tables)


def check(path):
    spec = importlib.util.spec_from_file_location("application", path)
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    _, schema = app.generate(0, 1)
    examples(schema)
    for seed in (2, 17, 47, 831):
        for size in (1, 3, 7, 17, 28, 32):
            tables, expr = app.generate(seed, size)
            assert expr == schema
            verify(tables, expr)
    for seed in range(512):
        verify(random_tables(seed), schema)


if __name__ == "__main__":
    check(sys.argv[1])
    print("Hand checks, 24 application cases and 512 randomized cases passed")
