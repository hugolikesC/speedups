"""Check the generated expression against direct invoices for small catalogues."""

import sys
from fractions import Fraction
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def shape(expr):
    if type(expr) is int:
        assert -1000000 <= expr <= 1000000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, left, right = expr
    assert type(op) is str
    if op == "col":
        assert type(left) is int and 0 <= left < 4
        assert type(right) is int and 0 <= right < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    ln, ld, lt = shape(left)
    rn, rd, rt = shape(right)
    return ln + rn + 1, 1 + max(ld, rd), lt * rt if op == "*" else lt + rt


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    left, right = evaluate(a, rows), evaluate(b, rows)
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    assert op == "*"
    return left * right


def invoice(mug, tea, biscuits, delivery):
    price, cost, grams, discount = mug
    postage, fixed, rate, carton = delivery
    receipts = Fraction(price + postage)
    expenses = Fraction(cost + fixed)
    weight = grams + carton
    for quantity, unit_price, unit_cost, unit_grams in (tea, biscuits):
        receipts += quantity * (unit_price - Fraction(unit_price * discount, 100))
        expenses += quantity * unit_cost
        weight += quantity * unit_grams
    expenses += rate * Fraction(weight, 1000)
    result = 1000 * (receipts - expenses)
    assert result.denominator == 1
    return result.numerator


def validate(seed, n):
    result = generate(seed, n)
    assert result == generate(seed, n)
    assert type(result) is tuple and len(result) == 2
    tables, expr = result
    assert type(tables) is tuple and len(tables) == 4
    for table, divisor in zip(tables, (1, 2, 3, 16)):
        assert type(table) is tuple and len(table) == max(1, n // divisor)
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -1000000 <= x <= 1000000 for x in row)
    nodes, depth, terms = shape(expr)
    assert nodes <= 127 and depth <= 32 and terms <= 64
    return tables, expr


def main():
    for seed in (0, 1, 57, 193):
        for n in (1, 2, 5, 8, 12, 32):
            tables, expr = validate(seed, n)
            # Restrict the largest small case while retaining multiple quotes.
            subset = tuple(table[:12] for table in tables)
            actual = expected = 0
            for rows in product(*subset):
                value = evaluate(expr, rows)
                direct = invoice(*rows)
                assert type(value) is int and value == direct
                actual += value
                expected += direct
            assert actual == expected

    tables, expr = validate(21, 8192)
    assert len({row[3] for row in tables[0]}) > 1
    assert len({row[2] for row in tables[3]}) > 1
    assert generate(1, 8)[0] != generate(2, 8)[0]
    loss = ((1500, 1100, 455, 15), (4, 35, 12, 5),
            (4, 90, 65, 24), (0, 360, 249, 100))
    assert evaluate(expr, loss) == invoice(*loss) == -10079
    for bad in (0, 8193):
        try:
            generate(1, bad)
        except ValueError:
            continue
        raise AssertionError("invalid size accepted")


if __name__ == "__main__":
    main()
