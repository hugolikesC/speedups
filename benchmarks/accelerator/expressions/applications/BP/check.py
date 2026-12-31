"""Validate the rental formula against direct itemized quotes on small catalogs."""

import os
import sys
from itertools import product
from math import prod
from operator import eq, le

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


def shape(expr, sources):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < 4
        assert type(b) is int and 0 <= b < 4
        sources.add(a)
        return 1, 1, 1
    assert op in ("+", "-", "*")
    na, da, wa = shape(a, sources)
    nb, db, wb = shape(b, sources)
    return 1 + na + nb, 1 + max(da, db), wa * wb if op == "*" else wa + wb


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    x, y = evaluate(a, rows), evaluate(b, rows)
    if op == "*":
        return x * y
    return x + y if op == "+" else x - y


def interpret(tables, edges, group, expr):
    assert prod(map(len, tables)) <= 4096
    comparisons = {"==": eq, "<=": le}
    totals = {}
    for rows in product(*tables):
        if all(comparisons[op](rows[p][a], rows[i][b])
               for i, (p, a, op, b) in enumerate(edges, 1)):
            key = rows[0][group]
            count, net = totals.get(key, (0, 0))
            totals[key] = count + 1, net + evaluate(expr, rows)
    return tuple((k, *totals[k]) for k in sorted(totals))


def itemized(tables):
    bookings, rigs, desks, vans = tables
    quotes = {}
    for days, minimum, km, budget in bookings:
        for lights, required, kg, hire in rigs:
            if lights < minimum:
                continue
            for profile, rental, minutes, labor in desks:
                if profile != required:
                    continue
                equipment = days * hire + days * rental + labor * minutes
                for capacity, fee, mileage, handling in vans:
                    if capacity < kg:
                        continue
                    delivery = 2 * fee + 4 * km * mileage + 2 * kg * handling
                    quotes.setdefault(days, []).append(budget - equipment - delivery)
    return tuple((d, len(costs), sum(costs)) for d, costs in sorted(quotes.items()))


def validate(seed, n):
    case = generate(seed, n)
    assert type(case) is tuple and len(case) == 4 and case == generate(seed, n)
    tables, edges, group, expr = case
    assert type(tables) is tuple and len(tables) == 4
    for table, divisor in zip(tables, (1, 2, 4, 3)):
        assert type(table) is tuple and len(table) == max(1, n // divisor)
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and 0 <= x <= 1_000_000 for x in row)
    assert type(group) is int and group == 0
    assert type(edges) is tuple and len(edges) == 3
    for i, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert all(type(x) is int for x in (p, a, b))
        assert 0 <= p < i and 0 <= a < 4 and 0 <= b < 4
        assert type(op) is str and op in ("<=", "==")
    assert {edge[2] for edge in edges} == {"<=", "=="}
    sources = set()
    nodes, depth, terms = shape(expr, sources)
    assert nodes <= 95 and depth <= 32 and terms <= 16 and sources == set(range(4))
    if n <= 16:
        assert interpret(*case) == itemized(tables)


def boundaries():
    _, edges, group, expr = generate(1, 1)
    # Exact capacity, a duplicate bid, a wrong profile and two near misses.
    bookings = ((2, 8, 10, 24000), (2, 8, 10, 23900), (2, 8, 10, 24100),
                (1, 8, 10, 20000), (3, 9, 10, 50000))
    rigs = ((8, 1, 200, 4000), (7, 1, 200, 3000))
    desks = ((1, 1000, 30, 100), (2, 900, 20, 100))
    vans = ((200, 2500, 100, 5),) * 2 + ((199, 2000, 90, 4),)
    tables = bookings, rigs, desks, vans
    assert interpret(tables, edges, group, expr) == itemized(tables) == (
        (1, 2, 2000), (2, 6, 0))


if __name__ == "__main__":
    for seed in (1, 2, 29, 1187):
        for n in (1, 3, 8, 16):
            validate(seed, n)
    validate(17, 8192)
    boundaries()
    print("All rental catalog and quote checks passed.")
