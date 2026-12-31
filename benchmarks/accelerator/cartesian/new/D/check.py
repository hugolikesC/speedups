"""Validate the formula against an independent cost difference."""

import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def shape(expr):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    tag, left, right = expr
    assert type(tag) is str
    if tag == "col":
        assert type(left) is type(right) is int
        assert 0 <= left < 3 and 0 <= right < 4
        return 1, 1, 1
    assert tag in ("+", "-", "*")
    a, b, c = shape(left)
    x, y, z = shape(right)
    terms = c * z if tag == "*" else c + z
    return 1 + a + x, 1 + max(b, y), terms


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    tag, left, right = expr
    if tag == "col":
        return rows[left][right]
    a = evaluate(left, rows)
    b = evaluate(right, rows)
    if tag == "+":
        return a + b
    if tag == "-":
        return a - b
    return a * b


def direct(order, district, quote):
    # Both invoices charge exactly the same amount for the books themselves.
    _, _, small, large = order
    fee_s, fee_l, per_kg, frequency = district
    tare_s, tare_l, price_s, price_l = quote
    cost_s = 1000 * (fee_s + price_s) + per_kg * tare_s
    cost_l = 1000 * (fee_l + price_l) + per_kg * tare_l
    return frequency * (large * cost_l - small * cost_s)


def check(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 2
    assert result == generate(seed, n)
    tables, expr = result
    assert type(tables) is tuple and len(tables) == 3
    assert tuple(map(len, tables)) == (n, (n + 3) // 4, (n + 31) // 32)
    for table in tables:
        assert type(table) is tuple
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and 1 <= x <= 1_000_000 for x in row)
    nodes, depth, terms = shape(expr)
    assert nodes <= 127 and depth <= 32 and terms <= 64
    for units, grams, small, large in tables[0]:
        a, b = (20, 32) if grams <= 340 else (12, 18) if grams <= 650 else (7, 11)
        assert (small - 1) * a < units <= small * a
        assert (large - 1) * b < units <= large * b
    assert all(a < b for a, b, _, _ in tables[1])
    assert all(a < b and p < q for a, b, p, q in tables[2])
    if n <= 33:
        actual = expected = 0
        for rows in product(*tables):
            value = evaluate(expr, rows)
            reference = direct(*rows)
            assert type(value) is int and value == reference
            actual += value
            expected += reference
        assert actual == expected
    return expr


if __name__ == "__main__":
    for seed in range(12):
        for size in (1, 4, 9, 33):
            check(seed, size)
    expression = check(53, 8192)
    zone = (200, 250, 30, 4)
    bid = (200, 320, 60, 90)
    assert evaluate(expression, ((18, 500, 2, 1), zone, bid)) == -729600
    assert evaluate(expression, ((6, 500, 1, 1), zone, bid)) == 334400
    print("OK")
