"""Independent checks for daily forecast errors and their units."""

import sys
from itertools import product
from operator import add, mul, sub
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
        assert type(a) is type(b) is int and 0 <= a < 3 and 0 <= b < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    na, da, ta = inspect_expr(a)
    nb, db, tb = inspect_expr(b)
    return na + nb + 1, max(da, db) + 1, ta * tb if op == "*" else ta + tb


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    return {"+": add, "-": sub, "*": mul}[op](evaluate(a, rows), evaluate(b, rows))


def shift_error(sales, pours):
    # Subtract planned milk from actual milk for one shift in mL.
    small, large, sold_small, sold_large = sales
    target_s, target_l, drawn_s, drawn_l = pours
    return sold_small * drawn_s + sold_large * drawn_l - small * target_s - large * target_l


def check(seed, n):
    batch = generate(seed, n)
    assert type(batch) is tuple and len(batch) == 2
    assert batch == generate(seed, n)
    tables, expr = batch
    assert type(tables) is tuple and len(tables) == 3
    assert tuple(map(len, tables)) == (n, n, max(1, n // 4))
    for table in tables:
        assert type(table) is tuple
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and 0 < x <= 1_000_000 for x in row)
    for small, large, measured_s, measured_l in tables[2]:
        assert small < large and measured_s < measured_l
        assert abs((measured_s - small) - (measured_l - large)) <= 7
    nodes, depth, terms = inspect_expr(expr)
    assert nodes <= 127 and depth <= 32 and terms == 64
    if n <= 12:
        measured = expected = 0
        for morning, afternoon, pours in product(*tables):
            error = shift_error(morning, pours) + shift_error(afternoon, pours)
            result = evaluate(expr, (morning, afternoon, pours))
            assert type(result) is int and result == error ** 2
            expected += error ** 2
            measured += result
        assert expected == measured
    return expr


def hand_checks(expr):
    # Opposite mix errors cancel before squaring, despite nonzero shift errors.
    morning, afternoon = (50, 20, 51, 19), (30, 10, 29, 11)
    for change in (-1, 0, 1):
        pours = (150, 220, 150 + change, 220)
        assert evaluate(expr, (morning, afternoon, pours)) == (80 * change) ** 2
    # One unexpected large sale at the standard pour adds exactly 220 mL.
    assert evaluate(expr, (morning, (30, 10, 29, 12), (150, 220, 150, 220))) == 48_400


if __name__ == "__main__":
    for seed in (0, 1, 73, -5):
        for size in (1, 3, 7, 12):
            check(seed, size)
    hand_checks(check(19, 8192))
