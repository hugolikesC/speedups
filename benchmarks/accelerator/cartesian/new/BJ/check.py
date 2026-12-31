"""Verify the expression bounds and compare with exact physical-unit calculations."""

import sys
from fractions import Fraction
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def shape(node):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 1
    assert type(node) is tuple and len(node) == 3
    op, a, b = node
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < 2
        assert type(b) is int and 0 <= b < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    na, da, ta = shape(a)
    nb, db, tb = shape(b)
    terms = ta * tb if op == "*" else ta + tb
    return 1 + na + nb, 1 + max(da, db), terms


def evaluate(node, rows):
    if type(node) is int:
        return node
    op, a, b = node
    if op == "col":
        return rows[a][b]
    x = evaluate(a, rows)
    y = evaluate(b, rows)
    if op == "*":
        return x * y
    return x + y if op == "+" else x - y


def direct(hour, array):
    beam, diffuse, air, cooling = hour
    watts, coefficient, rise, loss = array
    radiation = 10 * (beam + diffuse)
    temperature_slope = Fraction(coefficient, 10_000)

    def watt_hours(received):
        suns = Fraction(received, 1000)
        cell = air + (rise - cooling) * suns
        return watts * suns * (1 - temperature_slope * (cell - 25))

    reflected = Fraction(radiation * loss, 100)
    gain = watt_hours(radiation) - watt_hours(radiation - reflected)
    scaled = gain * 10**12
    assert scaled.denominator == 1 and scaled >= 0
    return scaled.numerator


def checked(seed, n):
    sample = generate(seed, n)
    assert type(sample) is tuple and len(sample) == 2 and sample == generate(seed, n)
    tables, expr = sample
    assert type(tables) is tuple and len(tables) == 2
    for table, size in zip(tables, (n, (n + 3) // 4)):
        assert type(table) is tuple and len(table) == size
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    nodes, depth, terms = shape(expr)
    assert nodes <= 127 and depth <= 32 and terms == 58
    return sample


def check():
    for seed in (5, 31, 73, 191):
        for n in (1, 4, 13, 25):
            tables, expr = checked(seed, n)
            actual = expected = 0
            for rows in product(*tables):
                value = evaluate(expr, rows)
                gain = direct(*rows)
                assert value == gain
                actual += value
                expected += gain
            assert actual == expected

    tables, expr = checked(91, 8192)
    assert any(loss == 0 for _, _, _, loss in tables[1])
    assert any(loss > 0 for _, _, _, loss in tables[1])
    # Full sun gives 4,500 Wh clean and 4,095 Wh with ten percent reflected.
    for loss, gain in ((0, 0), (10, 405)):
        rows = ((80, 20, 25, 5), (5000, 40, 30, loss))
        assert direct(*rows) == evaluate(expr, rows) == gain * 10**12


if __name__ == "__main__":
    check()
    print("All checks passed")
