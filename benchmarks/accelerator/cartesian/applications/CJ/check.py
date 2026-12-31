"""Validate expression structure and compare with a direct inventory calculation."""

import os
import sys
from itertools import product
from operator import add, mul, sub

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


def dimensions(tree):
    if type(tree) is int:
        assert abs(tree) <= 1_000_000
        return 1, 1, 1
    assert type(tree) is tuple and len(tree) == 3
    op, a, b = tree
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < 3
        assert type(b) is int and 0 <= b < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    na, da, ta = dimensions(a)
    nb, db, tb = dimensions(b)
    return 1 + na + nb, 1 + max(da, db), ta * tb if op == "*" else ta + tb


def evaluate(tree, rows):
    if type(tree) is int:
        return tree
    op, a, b = tree
    if op == "col":
        return rows[a][b]
    apply = {"+": add, "-": sub, "*": mul}[op]
    return apply(evaluate(a, rows), evaluate(b, rows))


def direct(snapshot, window, quote):
    stock, held, rate, goal = snapshot
    early, late, p, q = window
    cartons, quantity, price, fee = quote
    total = 0
    for days, share in ((early, p), (late, q)):
        remaining = stock - held - days * rate
        after_delivery = remaining + cartons * quantity
        total += share * (cartons * price + fee + (after_delivery - goal) ** 2)
    return total


def check(seed, n):
    batch = generate(seed, n)
    assert type(batch) is tuple and len(batch) == 2
    assert batch == generate(seed, n)
    tables, expr = batch
    assert type(tables) is tuple and len(tables) == 3
    assert tuple(map(len, tables)) == (n, n, (n + 3) // 4)
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= 65536
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
    nodes, depth, terms = dimensions(expr)
    assert nodes <= 127 and depth <= 32 and 1 <= terms <= 64
    for stock, held, rate, goal in tables[0]:
        assert 0 <= held <= stock and rate > 0 and goal in (rate, 2 * rate, 3 * rate)
    for early, late, p, q in tables[1]:
        assert 0 < early < late and p > 0 and q > 0 and p + q == 100
    for cartons, pack, price, fee in tables[2]:
        assert pack in (6, 12, 24) and 1 <= cartons * pack <= 144
        assert price > 0 and price % pack == 0
        assert (fee == 0) == (cartons * pack >= 120)
    if n <= 12:
        actual = sum(evaluate(expr, rows) for rows in product(*tables))
        expected = sum(direct(*rows) for rows in product(*tables))
        assert type(actual) is int and actual == expected


def main():
    # The on-time surplus is three units. A late delivery leaves a six-unit gap.
    _, expr = generate(0, 1)
    hand = ((10, 2, 3, 5), (2, 5, 70, 30), (1, 6, 300, 50))
    assert evaluate(expr, hand) == direct(*hand) == 36_710
    for seed in (0, 1, 35, 223):
        for n in (1, 2, 4, 5, 9, 12, 8192):
            check(seed, n)
    assert generate(0, 9)[0] != generate(1, 9)[0]


if __name__ == "__main__":
    main()
