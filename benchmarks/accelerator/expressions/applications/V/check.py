"""Check the exported schema against independent per-booking cost arithmetic."""

import operator
import sys
from itertools import product
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def inspect(expr):
    if type(expr) is int:
        assert abs(expr) <= 1000000
        return 1, 1, 1, set()
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is int and type(b) is int and 0 <= a < 4 and 0 <= b < 4
        return 1, 1, 1, {a}
    assert op in ("+", "-", "*")
    na, da, ta, sa = inspect(a)
    nb, db, tb, sb = inspect(b)
    return 1 + na + nb, 1 + max(da, db), ta * tb if op == "*" else ta + tb, sa | sb


def validate(seed, n):
    batch = generate(seed, n)
    assert type(batch) is tuple and len(batch) == 4 and batch == generate(seed, n)
    tables, edges, group, expr = batch
    assert type(tables) is tuple and len(tables) == 4
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= 16384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1000000 for x in row)
    bookings, lots, cases, routes = tables
    assert len(bookings) == n and len(lots) == (n + 1) // 2
    assert len(lots) <= len(cases) <= 2 * len(lots)
    assert n <= len(routes) <= 2 * n
    assert max(b[2] for b in bookings) <= min(c[0] for c in cases)
    assert {b[0] for b in bookings} == {r[1] for r in routes} == set(range(n))
    assert {l[0] for l in lots} == {c[1] for c in cases} == set(range(len(lots)))
    assert type(edges) is tuple and len(edges) == 3
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert all(type(x) is int for x in (p, a, b))
        assert 0 <= p < child and 0 <= a < 4 and 0 <= b < 4 and type(op) is str
    assert edges == ((0, 1, "<=", 1), (1, 0, "==", 1), (0, 0, "==", 1))
    assert type(group) is int and group == 1
    nodes, depth, terms, sources = inspect(expr)
    assert nodes <= 95 and depth <= 32 and terms == 8 and sources == {0, 1, 2, 3}
    return batch


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    x, y = evaluate(a, rows), evaluate(b, rows)
    return x + y if op == "+" else x - y if op == "-" else x * y


def exported(tables, edges, group, expr):
    assert prod(map(len, tables)) <= 4096
    compare = {"<=": operator.le, "==": operator.eq}
    sums = {}
    for rows in product(*tables):
        if all(compare[op](rows[p][a], rows[i][b])
               for i, (p, a, op, b) in enumerate(edges, 1)):
            sums.setdefault(rows[0][group], []).append(evaluate(expr, rows))
    return {day: (len(items), sum(items)) for day, items in sums.items()}


def direct(tables):
    bookings, lots, cases, routes = tables
    stock = {lot: (last, unit, fee) for lot, last, unit, fee in lots}
    result = {}
    for event, day, guests, rate in bookings:
        for km, booking, tariff, flat in routes:
            if booking != event:
                continue
            for size, lot, pack, waste in cases:
                last, unit, storage = stock[lot]
                if day > last:
                    continue
                extra = size - guests
                savings = guests * (rate - unit) - extra * (unit + waste)
                savings -= pack + day * storage + km * tariff + flat
                number, total = result.get(day, (0, 0))
                result[day] = number + 1, total + savings
    return result


def main():
    for seed in (0, 2, 53, 9201):
        for n in (1, 3, 8):
            batch = validate(seed, n)
            assert exported(*batch) == direct(batch[0])
    _, edges, group, expr = validate(114, 8192)
    # Both bookings on the final day qualify. The later one does not.
    # Savings of 1078 cents and a loss of 1078 cents cancel exactly.
    example = (
        ((10, 2, 60, 80), (11, 3, 60, 80), (12, 2, 40, 65)),
        ((8, 2, 32, 10),),
        ((96, 8, 50, 5),),
        ((10, 10, 30, 100), (10, 11, 30, 100), (4, 12, 39, 100)),
    )
    assert exported(example, edges, group, expr) == direct(example) == {2: (2, 0)}
    print("Schema, generation and independent cost checks passed")


if __name__ == "__main__":
    main()
