"""Check query structure and compare it with kilometre-by-kilometre bills."""

import os
import sys
from itertools import product
from math import prod
from operator import add, eq, lt, mul, sub

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


TEST = {"<": lt, "==": eq}
ARITH = {"+": add, "-": sub, "*": mul}


def inspect(node):
    if type(node) is int:
        assert -1_000_000 <= node <= 1_000_000
        return 1, 1, 1, set()
    assert type(node) is tuple and len(node) == 3
    op, x, y = node
    assert type(op) is str
    if op == "col":
        assert type(x) is type(y) is int and 0 <= x < 4 and 0 <= y < 4
        return 1, 1, 1, {x}
    assert op in ARITH
    a, da, ta, sa = inspect(x)
    b, db, tb, sb = inspect(y)
    terms = ta * tb if op == "*" else ta + tb
    return 1 + a + b, 1 + max(da, db), terms, sa | sb


def validate(case, n):
    assert type(case) is tuple and len(case) == 4
    tables, edges, group, expr = case
    assert type(tables) is tuple and len(tables) == 4
    sizes = (3 * ((n + 31) // 32), n, (n + 7) // 8, (n + 47) // 48)
    assert tuple(map(len, tables)) == sizes
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= 16_384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    assert type(edges) is tuple and type(group) is int and group == 3
    assert edges == ((0, 0, "<", 1), (1, 0, "==", 1), (1, 2, "==", 3))
    for i, edge in enumerate(edges, 1):
        assert type(edge) is tuple
        p, a, op, b = edge
        assert type(p) is type(a) is type(b) is int and 0 <= p < i
        assert type(op) is str and op in TEST
    nodes, depth, terms, sources = inspect(expr)
    assert nodes <= 95 and depth <= 32 and terms == 14 and sources == set(range(4))

    rules, trips, contracts, depots = tables
    accounts = {row[1] for row in contracts}
    origins = {row[3] for row in depots}
    assert len(accounts) == len(contracts) and len(origins) == len(depots)
    assert all(ac in accounts and d in origins and km > 0 and vans > 0
               for ac, km, d, vans in trips)
    assert all(0 <= v + p < 100 and 0 <= w <= 100 for v, _, p, w in contracts)
    assert all(r + f > 0 and h > 0 for r, f, h, _ in depots)
    cards = {}
    for start, change, fee, card in rules:
        assert start > 0 and fee >= 0
        cards.setdefault(card, []).append((start, change))
    assert len(cards) * 3 == len(rules)
    for steps in cards.values():
        (x, a), (y, b), (z, c) = sorted(steps)
        assert x < y < z and a > 0 and b > 0 and c < 0 and a + b + c > 0


def evaluate(node, rows):
    if type(node) is int:
        return node
    op, a, b = node
    if op == "col":
        return rows[a][b]
    return ARITH[op](evaluate(a, rows), evaluate(b, rows))


def direct(tables, edges, group, expr):
    assert prod(map(len, tables)) <= 5000
    groups = {}
    for rows in product(*tables):
        if all(TEST[op](rows[p][a], rows[i][b])
               for i, (p, a, op, b) in enumerate(edges, 1)):
            key = rows[0][group]
            count, total = groups.get(key, (0, 0))
            groups[key] = count + 1, total + evaluate(expr, rows)
    return tuple((key, *groups[key]) for key in sorted(groups))


def invoices(tables):
    """Change the running price at each marker before billing the next km."""
    rules, trips, contracts, depots = tables
    discounts = {ac: (v + p, w) for v, ac, p, w in contracts}
    factors = {d: (r + f, h) for r, f, h, d in depots}
    cards = {}
    for start, delta, fee, card in rules:
        cards.setdefault(card, {})[start] = (delta, fee)
    answer = []
    for card, markers in sorted(cards.items()):
        hits = total = 0
        for account, km, depot, vans in trips:
            rebate, waiver = discounts[account]
            mileage, handling = factors[depot]
            rate = charge = 0
            for position in range(km):
                if position in markers:
                    change, fee = markers[position]
                    rate += change
                    hits += 1
                    charge += fee * handling * (100 - waiver)
                charge += rate * mileage * (100 - rebate)
            total += charge * vans
        if hits:
            answer.append((card, hits, total))
    return tuple(answer)


def boundaries():
    _, edges, group, expr = generate(1, 1)
    rules = ((10, 20, 100, 17), (25, 10, 50, 17), (40, -12, 0, 17))
    contracts = ((10, 41, 5, 25),)
    depots = ((110, -10, 120, 2),)
    for km, hits, cost in ((10, 0, 0), (11, 1, 1_070_000), (25, 1, 3_450_000),
                           (40, 2, 7_725_000), (41, 3, 7_878_000)):
        trips = ((41, km, 2, 2),) * 2
        tables = (rules, trips, contracts, depots)
        expected = ((17, 2 * hits, 4 * cost),) if hits else ()
        assert direct(tables, edges, group, expr) == invoices(tables) == expected


if __name__ == "__main__":
    boundaries()
    for seed in (-7, 0, 1, 2, 899):
        for n in (1, 5, 17, 33, 49, 52):
            case = generate(seed, n)
            assert case == generate(seed, n)
            validate(case, n)
            assert direct(*case) == invoices(case[0]), (seed, n)
    case = generate(71, 8192)
    validate(case, 8192)
    assert case == generate(71, 8192)
    assert len(set(case[0][1])) < 8192
    print("Passed 30 manifest comparisons, five boundary bills and full-size validation.")
