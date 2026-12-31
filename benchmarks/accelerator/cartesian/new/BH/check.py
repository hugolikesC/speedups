"""Check the formula against an hourly inventory ledger on tiny scenarios."""

from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def shape(expr):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str and op in ("col", "+", "-", "*")
    if op == "col":
        assert type(a) is type(b) is int and 0 <= a < 3 and 0 <= b < 4
        return 1, 1, 1
    na, da, ta = shape(a)
    nb, db, tb = shape(b)
    return na + nb + 1, max(da, db) + 1, ta * tb if op == "*" else ta + tb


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


def ledger(rows):
    (delivered, first, second, back), (start, middle, end, pickup), quote = rows
    rate, handling, pass_fee, pass_handling = quote
    receipts = {0: delivered, start: -first, middle: -second, end: back}
    balance = regular = moves = 0
    reserved = pass_fee
    for hour in range(pickup + 1):
        change = receipts.get(hour, 0) if hour < pickup else -balance
        balance += change
        assert balance >= 0
        moves += abs(change)
        regular += abs(change) * handling + balance * rate
        reserved += abs(change) * pass_handling
    assert balance == 0 and moves == 2 * (delivered + back)
    return regular - reserved


def check(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 2
    assert result == generate(seed, n)
    tables, expr = result
    nodes, depth, terms = shape(expr)
    assert nodes <= 127 and depth <= 32 and 1 <= terms <= 64
    assert type(tables) is tuple and len(tables) == 3
    for table in tables:
        assert type(table) is tuple and len(table) == n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and 0 <= x <= 1_000_000 for x in row)
    for stock, display, refill, back in tables[0]:
        assert display > 0 and back <= display + refill <= stock
    for a, b, c, d in tables[1]:
        assert 0 < a < b < c < d
    for rate, handling, fee, reduced in tables[2]:
        assert 0 < reduced < handling and fee in tuple(24 * rate * k for k in (8, 10, 12, 14))
    if n <= 5:
        for rows in product(*tables):
            assert evaluate(expr, rows) == ledger(rows)
    return expr


def main():
    for seed in (1, 2, 11, 47):
        for n in (1, 2, 5):
            check(seed, n)
    expr = check(97, 8192)
    quote = (10, 50, 2400, 40)
    for manifest, hours, expected in (
        ((6, 4, 2, 0), (2, 5, 9, 10), -2100),
        ((10, 4, 2, 0), (16, 20, 26, 29), 0),
        ((24, 8, 0, 4), (16, 21, 27, 41), 6560),
    ):
        rows = manifest, hours, quote
        assert evaluate(expr, rows) == ledger(rows) == expected
    print("All checks passed")


if __name__ == "__main__":
    main()
