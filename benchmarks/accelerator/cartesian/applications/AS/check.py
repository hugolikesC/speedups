"""Check the formula against exact invoices in metres and cents."""

import os
import sys
from fractions import Fraction
from itertools import product

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


def inspect(expr, references):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is type(b) is int and 0 <= a < 4 and 0 <= b < 4
        references.add((a, b))
        return 1, 1, 1
    assert op in ("+", "-", "*")
    na, da, ta = inspect(a, references)
    nb, db, tb = inspect(b, references)
    return na + nb + 1, max(da, db) + 1, ta * tb if op == "*" else ta + tb


def validate(payload, n):
    assert type(payload) is tuple and len(payload) == 2
    tables, expr = payload
    assert type(tables) is tuple and len(tables) == 4
    for table, divisor in zip(tables, (1, 2, 3, 8)):
        assert type(table) is tuple and len(table) == (n + divisor - 1) // divisor
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and 0 <= x <= 1_000_000 for x in row)
    clearance = max(row[1] for row in tables[3])
    assert all(2 * clearance < w <= h and s > 0 and q > 0 for w, h, s, q in tables[0])
    refs = set()
    nodes, depth, terms = inspect(expr, refs)
    assert nodes <= 127 and depth <= 32 and terms == 27 <= 64
    assert refs == set(product(range(4), repeat=2))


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


def invoice(rows):
    order, face, back, padding = rows
    width, length, seam = (Fraction(mm, 1000) for mm in order[:3])
    price, gap, stitch_rate, cut_fee = padding
    inset = Fraction(gap, 1000)
    perimeter = width + length + width + length
    piece = cut_fee + stitch_rate * perimeter
    piece += price * (width - inset - inset) * (length - inset - inset)
    fees = 0
    for rate, across, along, setup in (face, back):
        extra_width = seam + Fraction(across, 1000)
        extra_length = seam + Fraction(along, 1000)
        area = (width + 2 * extra_width) * (length + 2 * extra_length)
        piece += rate * area
        fees += setup
    return (piece * order[3] + fees) * 1_000_000


def check():
    manual = (
        (300, 400, 10, 4),
        (1000, 0, 0, 25),
        (800, 5, 0, 0),
        (500, 5, 60, 20),
    )
    expr = generate(2, 1)[1]
    base = evaluate(expr, manual)
    assert base == invoice(manual) == 1_648_320_000
    # A millimetre more seam per edge adds 1484 and 1504 square millimetres.
    wider = ((300, 400, 11, 4), *manual[1:])
    assert evaluate(expr, wider) - base == 4 * (1484 * 1000 + 1504 * 800)
    double = ((300, 400, 10, 8), *manual[1:])
    assert evaluate(expr, double) == 2 * base - 25_000_000
    for seed in (2, 11, 23):
        for n in (1, 5, 11):
            payload = generate(seed, n)
            validate(payload, n)
            assert payload == generate(seed, n)
            tables, expr = payload
            observed = expected = 0
            for rows in product(*tables):
                actual = evaluate(expr, rows)
                amount = invoice(rows)
                assert type(actual) is int and actual == amount and amount.denominator == 1
                observed += actual
                expected += amount
            assert observed == expected

    large = generate(42, 8192)
    validate(large, 8192)
    orders, faces, backs, padding = large[0]
    assert any(w == h for w, h, _, _ in orders)
    assert any(h > 2 * w for w, h, _, _ in orders)
    for cloth in (faces, backs):
        assert {row[1] == 0 for row in cloth} == {False, True}
    assert len({row[1] for row in padding}) > 1
    assert generate(2, 11)[0] != generate(11, 11)[0]
    for bad in (0, 8193):
        try:
            generate(0, bad)
        except ValueError:
            continue
        raise AssertionError(bad)


if __name__ == "__main__":
    check()
    print("Validated bounds, exact invoices and maximum generation size")
