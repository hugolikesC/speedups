"""Validate menu syntax, dimensions and staffing costs on tiny catalogs."""

import sys
from itertools import product
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _event, generate


def shape(expr):
    if type(expr) is int:
        assert -1000000 <= expr <= 1000000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < 3
        assert type(b) is int and 0 <= b < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    na, da, ta = shape(a)
    nb, db, tb = shape(b)
    terms = ta * tb if op == "*" else ta + tb
    return 1 + na + nb, 1 + max(da, db), terms


def evaluate(expr, menu):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return menu[a][b]
    x, y = evaluate(a, menu), evaluate(b, menu)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    return x * y


def check(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 2
    assert result == generate(seed, n)
    tables, expr = result
    assert type(tables) is tuple and len(tables) == 3
    assert tuple(map(len, tables)) == (n, (3 * n + 3) // 4, (n + 1) // 2)
    guests, prep, finish = _event(Random(seed))
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= 8192
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and 1 <= x <= 1000000 for x in row)
            assert row[0] <= guests and row[2] <= 3
    nodes, depth, terms = shape(expr)
    assert nodes <= 127 and depth <= 32 and terms == 32

    if n <= 9:
        formula_total = expected_total = 0
        for menu in product(*tables):
            advance = service = 0
            for batches, seconds, steps, per_step in menu:
                advance += batches * seconds
                service += guests * steps * per_step
            expected = (advance - guests * prep)**2 + (service - guests * finish)**2
            actual = evaluate(expr, menu)
            assert actual == expected
            formula_total += actual
            expected_total += expected
        assert formula_total == expected_total
    return guests, prep, finish


def main():
    profiles = {check(seed, n) for seed in (0, 1, 2, 6, 19) for n in (1, 2, 5, 9)}
    assert len(profiles) >= 3
    check(547, 8192)
    for n in (0, 8193):
        try:
            generate(547, n)
        except ValueError:
            continue
        raise AssertionError("out-of-range catalog size accepted")
    print("Menu dimensions, expression bounds and direct staffing checks passed")


if __name__ == "__main__":
    main()
