"""Check the expression grammar, integer units and small scenario totals."""

from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def shape(expr, table_count):
    if type(expr) is int:
        assert -1_000_000 <= expr <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, left, right = expr
    assert type(op) is str
    if op == "col":
        assert type(left) is int and 0 <= left < table_count
        assert type(right) is int and 0 <= right < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    a, h, s = shape(left, table_count)
    b, k, t = shape(right, table_count)
    return 1 + a + b, 1 + max(h, k), s * t if op == "*" else s + t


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


def harvest_mg(plot, plan, season):
    area, reserve, baseline, heat_rate = plot
    optimum, gain, sensitivity, shift = plan
    rainfall, days, light, loss = season
    shortfall = optimum - reserve - rainfall
    yield_kg = baseline + gain + light - sensitivity * shortfall**2
    yield_kg -= (days + shift) * heat_rate
    assert yield_kg > 0
    gross_mg = yield_kg * area * 1_000_000 // 10_000
    return gross_mg - gross_mg * loss // 100


def check(seed, n):
    batch = generate(seed, n)
    assert batch == generate(seed, n)
    assert type(batch) is tuple and len(batch) == 2
    tables, expr = batch
    assert type(tables) is tuple and len(tables) == 3
    assert tuple(map(len, tables)) == (n, (n + 15) // 16, n)
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= 65536
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    size, depth, terms = shape(expr, len(tables))
    assert size <= 127 and depth <= 32 and terms <= 64
    if n <= 33:
        actual = expected = 0
        for rows in product(*tables):
            observed = value(expr, rows)
            direct = harvest_mg(*rows)
            assert type(observed) is int and observed == direct
            actual += observed
            expected += direct
        assert actual == expected
    return expr


def main():
    for seed in (0, 17, 54):
        for n in (1, 4, 17, 33):
            check(seed, n)
    expr = check(23, 8192)
    # Two hectares at 6062 kg per hectare, with two percent harvest loss.
    for rain in (35, 41):
        rows = ((20000, 8, 6500, 40), (46, 100, 2, 0), (rain, 13, 0, 2))
        assert value(expr, rows) == harvest_mg(*rows) == 11_881_520_000
    assert generate(1, 17)[0] != generate(2, 17)[0]
    print("Passed generator checks")


if __name__ == "__main__":
    main()
