"""Compare the generated polynomial with an independent three-point integral."""

import sys
from fractions import Fraction
from itertools import product
from operator import add, mul, sub
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def shape(expr, table_count):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < table_count
        assert type(b) is int and 0 <= b < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    na, da, ta = shape(a, table_count)
    nb, db, tb = shape(b, table_count)
    return 1 + na + nb, 1 + max(da, db), ta * tb if op == "*" else ta + tb


def evaluate(expr, choice):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return choice[a][b]
    return {"+": add, "-": sub, "*": mul}[op](evaluate(a, choice), evaluate(b, choice))


def energy(choice):
    opening, closing, *packages = choice

    def watts(step):
        total = 0
        for a, b, (units, idle, slope, curve) in zip(opening, closing, packages):
            x = Fraction((2 - step) * a + step * b, 200)
            total += units * (idle + slope * x + curve * x**2)
        return total

    # Simpson's rule integrates quadratic power exactly over three seconds.
    result = (watts(0) + 4 * watts(1) + watts(2)) * 3_000_000 / 6
    assert result.denominator == 1
    return result.numerator


def validate(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 2
    assert result == generate(seed, n)
    tables, expr = result
    assert type(tables) is tuple and len(tables) == 6
    for i, table in enumerate(tables):
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
            if i < 2:
                assert all(0 <= x <= 100 for x in row)
            else:
                count, idle, slope, curve = row
                assert count > 0 and count % 2 == 0 and idle > 0
                assert slope > 0 and slope + 2 * curve > 0
    nodes, depth, terms = shape(expr, len(tables))
    assert nodes <= 127 and depth <= 32 and terms <= 64
    assert terms == 24
    return tables, expr


def main():
    for seed, n in ((7, 1), (0, 5), (9, 13), (23, 17)):
        tables, expr = validate(seed, n)
        actual = expected = 0
        for choice in product(*tables):
            value = evaluate(expr, choice)
            direct = energy(choice)
            assert type(value) is int and value == direct
            actual += value
            expected += direct
        assert actual == expected

    tables, expr = validate(31, 8192)
    for idx in (0, -1):
        choice = tuple(table[idx] for table in tables)
        assert evaluate(expr, choice) == energy(choice)
    packages = ((2, 5, 105, -10),) * 4
    for level, watts in ((0, 5), (100, 100)):
        choice = ((level,) * 4,) * 2 + packages
        assert evaluate(expr, choice) == 8 * watts * 3_000_000


if __name__ == "__main__":
    main()
