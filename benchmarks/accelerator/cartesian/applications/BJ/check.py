"""Validate the expression and reconcile small quotes using exact cent amounts."""

import sys
from fractions import Fraction
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def inspect_expr(expr):
    if type(expr) is int:
        assert -1_000_000 <= expr <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < 3
        assert type(b) is int and 0 <= b < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    na, da, ta = inspect_expr(a)
    nb, db, tb = inspect_expr(b)
    terms = ta * tb if op == "*" else ta + tb
    return na + nb + 1, max(da, db) + 1, terms


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    x, y = evaluate(a, rows), evaluate(b, rows)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    return x * y


def invoice(package, route, fuel):
    mass, volume, handling, credit = package
    city, highway, dispatch, rate = route
    price, reference, city_ml, highway_ml = fuel
    cents = Fraction(handling + dispatch - credit)
    load_share = Fraction(mass + volume, 1000)
    for km, ml_per_km in ((city, city_ml), (highway, highway_ml)):
        cents += Fraction(km * rate * (mass + volume), 1000)
        litres = Fraction(km * ml_per_km, 1000)
        cents += load_share * (litres * price - litres * reference)
    scaled = cents * 1_000_000
    assert scaled.denominator == 1
    return scaled.numerator


def checked(seed, n):
    payload = generate(seed, n)
    assert type(payload) is tuple and len(payload) == 2
    assert payload == generate(seed, n)
    tables, expr = payload
    assert type(tables) is tuple and len(tables) == 3
    sizes = (n, (n + 3) // 4, (n + 15) // 16)
    for table, size in zip(tables, sizes):
        assert type(table) is tuple and len(table) == size
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -1_000_000 <= x <= 1_000_000 for x in row)
    nodes, depth, terms = inspect_expr(expr)
    assert nodes <= 127 and depth <= 32 and terms == 15
    assert all(row[2] > row[3] for row in tables[2])
    return tables, expr


def check():
    for seed in (2, 19, 791):
        for n in (1, 4, 19, 33):
            tables, expr = checked(seed, n)
            amount = expected = 0
            for rows in product(*tables):
                value = evaluate(expr, rows)
                direct = invoice(*rows)
                assert value == direct
                amount += value
                expected += direct
            assert amount == expected

    tables, expr = checked(91, 8192)
    assert any(city and not highway for city, highway, _, _ in tables[1])
    assert any(pump < reference for pump, reference, _, _ in tables[2])
    assert any(pump > reference for pump, reference, _, _ in tables[2])
    package = (1, 1, 100, 10)
    route = (10, 20, 200, 50)
    for price, expected in ((130, 292_860_000), (150, 293_000_000), (170, 293_140_000)):
        rows = (package, route, (price, 150, 150, 100))
        assert evaluate(expr, rows) == invoice(*rows) == expected
    for n in (0, 8193):
        try:
            generate(3, n)
        except ValueError:
            continue
        raise AssertionError("Invalid size accepted")


if __name__ == "__main__":
    check()
    print("All generator and quote checks passed")
