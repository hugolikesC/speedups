"""Validate the formula and compare small batches with physical sheet counts."""

import sys
from itertools import product
from operator import add, mul, sub
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def inspect(expr, used):
    if type(expr) is int:
        assert -1_000_000 <= expr <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, left, right = expr
    assert type(op) is str
    if op == "col":
        assert type(left) is int and 0 <= left < 3
        assert type(right) is int and 0 <= right < 4
        used.add((left, right))
        return 1, 1, 1
    assert op in ("+", "-", "*")
    ln, ld, lt = inspect(left, used)
    rn, rd, rt = inspect(right, used)
    terms = lt * rt if op == "*" else lt + rt
    return 1 + ln + rn, 1 + max(ld, rd), terms


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    fn = {"+": add, "-": sub, "*": mul}[op]
    return fn(evaluate(a, rows), evaluate(b, rows))


def physical_mass(order, layout, stock):
    lots, extra, front, back = order
    width, height, _, setup = layout
    basis, coat, trim, proofs = stock
    # Infer the grid from the dimensions, ignoring the recorded sheet yield.
    cards = (width // 106) * (height // 156)
    sheets, remainder = divmod(120 * lots + 120 * extra, cards)
    assert remainder == 0
    sheets += setup + front * proofs + back * proofs
    border = 2 * trim * (width + height) + 4 * trim * trim
    purchased_area = sheets * (width * height + border)
    return purchased_area * basis + purchased_area * coat


def check(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 2
    assert result == generate(seed, n)
    tables, expr = result
    assert type(tables) is tuple and len(tables) == 3
    assert tuple(map(len, tables)) == (n, (n + 11) // 12, (n + 5) // 6)
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= 65536
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -1_000_000 <= x <= 1_000_000 for x in row)
    for width, height, per_lot, _ in tables[1]:
        assert (width // 106) * (height // 156) * per_lot == 120

    used = set()
    nodes, depth, terms = inspect(expr, used)
    assert nodes <= 127 and depth <= 32 and terms <= 64
    assert used == set(product(range(3), range(4)))
    sample = ((1, 0, 1, 0), (220, 328, 30, 10), (250, 0, 2, 5))
    assert evaluate(expr, sample) == physical_mass(*sample) == 836_640_000

    if n <= 37:
        total = expected = 0
        for rows in product(*tables):
            actual = evaluate(expr, rows)
            direct = physical_mass(*rows)
            assert type(actual) is int and actual == direct
            total += actual
            expected += direct
        assert total == expected


if __name__ == "__main__":
    assert generate(2, 25)[0] != generate(19, 25)[0]
    for seed in (2, 19, 504, 711):
        for n in (1, 6, 7, 12, 13, 25, 37):
            check(seed, n)
    check(3, 8192)
    print("Printed sheet model checks passed.")
