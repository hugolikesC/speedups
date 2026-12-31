"""Verify the generator and cross-check small orders with exact fractions."""

import os
import sys
from fractions import Fraction
from itertools import product

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


def shape(expr, used):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < 4
        assert type(b) is int and 0 <= b < 4
        used.add((a, b))
        return 1, 1, 1
    assert op in ("+", "-", "*")
    na, da, ta = shape(a, used)
    nb, db, tb = shape(b, used)
    return 1 + na + nb, 1 + max(da, db), ta * tb if op == "*" else ta + tb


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


def direct(order, lot, delivery, session):
    crop, packs, beds, spaces = order
    vendor, variety, seeds, rate = lot
    sent, transit, shipper, _ = delivery
    day, survival, spare, communal = session
    if variety != crop or shipper != vendor or sent + transit >= day:
        return None
    per_packet = seeds * Fraction(rate, 100) * Fraction(survival, 100)
    plants = sum(per_packet for _ in range(packs))
    plants -= sum(spaces + spare for _ in range(beds))
    return crop, (plants - communal) * 10_000


def verify_small(tables, edges, group, expr):
    expected, actual = {}, {}
    for rows in product(*tables):
        choice = direct(*rows)
        if choice is not None:
            crop, balance = choice
            assert balance.denominator == 1
            count, total = expected.get(crop, (0, 0))
            expected[crop] = count + 1, total + balance.numerator
        for i, (p, a, op, b) in enumerate(edges, 1):
            x, y = rows[p][a], rows[i][b]
            if not (x == y if op == "==" else x < y):
                assert choice is None
                break
        else:
            key, amount = rows[0][group], evaluate(expr, rows)
            assert (key, amount) == choice
            count, total = actual.get(key, (0, 0))
            actual[key] = count + 1, total + amount
    assert expected == actual and actual
    return actual


def check(seed, n):
    args = generate(seed, n)
    assert type(args) is tuple and len(args) == 4 and args == generate(seed, n)
    tables, edges, group, expr = args
    assert type(tables) is tuple and len(tables) == 4
    assert tuple(map(len, tables)) == (n, (n + 2) // 3, (n + 1) // 2, (n + 4) // 5)
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for i, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert all(type(x) is int for x in (p, a, b))
        assert 0 <= p < i and 0 <= a < 4 and 0 <= b < 4
        assert type(op) is str and op in ("==", "<")
    assert {edge[2] for edge in edges} == {"==", "<"}
    assert type(group) is int and group == 0
    fields = set()
    nodes, depth, terms = shape(expr, fields)
    assert nodes <= 95 and depth <= 32 and 1 <= terms <= 16
    assert {i for i, _ in fields} == {0, 1, 3}
    orders, lots, deliveries, sessions = tables
    assert {o[0] for o in orders} <= {lot[1] for lot in lots}
    assert {lot[0] for lot in lots} <= {d[2] for d in deliveries}
    assert all(d[0] + d[1] == d[3] < sessions[-1][0] for d in deliveries)
    if n <= 20:
        verify_small(*args)


if __name__ == "__main__":
    for seed in (1, 2, 3):
        for n in (1, 4, 9, 15, 20):
            check(seed, n)
    assert generate(1, 15) != generate(2, 15)
    check(17, 8192)

    # Same-day delivery fails. Equal and opposite balances still count.
    _, edges, group, expr = generate(5, 1)
    sample = (((0, 1, 1, 12),), ((9, 0, 20, 80),), ((4, 2, 9, 6),),
              ((6, 100, 0, 0), (7, 100, 0, 0), (8, 75, 0, 4)))
    assert verify_small(sample, edges, group, expr) == {0: (2, 0)}
