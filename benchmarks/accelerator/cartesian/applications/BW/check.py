"""Validate the expression and compare tiny orders with itemized billing."""

import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def inspect_expr(expr, tables):
    if type(expr) is int:
        assert abs(expr) <= 1000000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, left, right = expr
    assert type(op) is str
    if op == "col":
        assert type(left) is int and 0 <= left < len(tables)
        assert type(right) is int and 0 <= right < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    a, da, ta = inspect_expr(left, tables)
    b, db, tb = inspect_expr(right, tables)
    return 1 + a + b, 1 + max(da, db), ta * tb if op == "*" else ta + tb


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


def invoice(order, supplier, ink, crew):
    units, proofs, colours, sale = order
    blank, rebate, band, shipping = supplier
    price, grams, residue, mixing = ink
    setup, wash, minutes, wage = crew
    proceeds = units * sale
    expenses = shipping + units * band
    used = 0
    for _ in range(colours):
        expenses += mixing + (setup + wash) * wage
        used += residue
    for _ in range(units + proofs):
        expenses += blank - rebate
        expenses += minutes * wage * colours
        used += grams * colours
    return 1000 * (proceeds - expenses) - price * used


def check(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 2
    assert result == generate(seed, n)
    tables, expr = result
    assert type(tables) is tuple and 2 <= len(tables) <= 6
    assert tuple(map(len, tables)) == tuple((n + d - 1) // d for d in (1, 2, 3, 4))
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1000000 for x in row)
    nodes, depth, terms = inspect_expr(expr, tables)
    assert nodes <= 127 and depth <= 32 and terms <= 64
    if n <= 7:
        calculated = itemized = 0
        for rows in product(*tables):
            actual = evaluate(expr, rows)
            expected = invoice(*rows)
            assert actual == expected
            calculated += actual
            itemized += expected
        assert calculated == itemized


def main():
    # Revenue is 14,400 cents, other charges are 8,804 cents and 200 grams
    # of ink at 2,753 cents per kilogram costs 550.6 cents.
    example = ((12, 3, 2, 1200), (300, 24, 20, 800),
               (2753, 5, 25, 300), (15, 6, 1, 42))
    _, expr = generate(0, 1)
    assert invoice(*example) == evaluate(expr, example) == 5045400
    for seed in (0, 9, 41, 83):
        for size in (1, 2, 4, 7):
            check(seed, size)
    check(7, 8192)
    assert generate(9, 7)[0] != generate(41, 7)[0]
    for invalid in (0, 8193, True):
        try:
            generate(9, invalid)
        except ValueError:
            continue
        raise AssertionError("Invalid order count accepted")
    print("OK")


if __name__ == "__main__":
    main()
