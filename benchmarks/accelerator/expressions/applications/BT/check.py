"""Verify the schema and independently price the feasible deliveries."""

from itertools import product
from math import prod
from operator import add, eq, le, mul, sub
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


OPS = {"+": add, "-": sub, "*": mul}
MATCH = {"==": eq, "<=": le}


def shape(expr, count):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < count
        assert type(b) is int and 0 <= b < 4
        return 1, 1, 1
    assert op in OPS
    m, h, u = shape(a, count)
    n, k, v = shape(b, count)
    return 1 + m + n, 1 + max(h, k), u * v if op == "*" else u + v


def value(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    return OPS[op](value(a, rows), value(b, rows))


def interpret(tables, edges, group, expr):
    assert prod(map(len, tables)) < 10000
    totals = {}
    for rows in product(*tables):
        if all(MATCH[op](rows[p][a], rows[c][b])
               for c, (p, a, op, b) in enumerate(edges, 1)):
            branch = rows[0][group]
            count, cents = totals.get(branch, (0, 0))
            totals[branch] = count + 1, cents + value(expr, rows)
    return tuple((key, *totals[key]) for key in sorted(totals))


def manual(orders, bids, trucks, docks):
    charges = {}
    for branch, kind, bags, route in orders:
        for ingredient, price, bag_fee, pick in bids:
            if kind != ingredient:
                continue
            materials = 25 * bags * price + bags * bag_fee + pick
            for limit, height, fixed, mileage in trucks:
                if bags > limit:
                    continue
                transport = fixed + route * mileage * 2
                for clearance, setup, lift, rate in docks:
                    if height > clearance:
                        continue
                    labour = setup * rate + bags * lift * rate
                    charges.setdefault(branch, []).append(materials + transport + labour)
    return tuple((key, len(costs), sum(costs)) for key, costs in sorted(charges.items()))


def check(seed, n):
    job = generate(seed, n)
    assert type(job) is tuple and len(job) == 4 and job == generate(seed, n)
    tables, edges, group, expr = job
    assert type(tables) is tuple and len(tables) == 4
    assert tuple(map(len, tables)) == (n, (n+7)//8, (n+15)//16, (n+31)//32)
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= 16384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    assert type(group) is int and group == 0
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert type(op) is str and op in MATCH
        assert all(type(x) is int for x in (p, a, b))
        assert 0 <= p < child and 0 <= a <= 3 and 0 <= b <= 3
    assert {edge[2] for edge in edges} == {"==", "<="}
    nodes, depth, terms = shape(expr, len(tables))
    assert nodes <= 95 and depth <= 32 and terms <= 16
    if n <= 65:
        assert interpret(*job) == manual(*tables)
    return edges, group, expr


def main():
    for seed in (0, 1, 2, 91):
        for size in (1, 7, 17, 33):
            check(seed, size)
    check(51, 65)
    edges, group, expr = check(17, 8192)
    # Exactly one truck and one bay fit at equality. Each bid counts.
    boundary = (
        ((7, 3, 4, 10), (8, 4, 5, 12)),
        ((3, 100, 5, 20), (3, 100, 5, 20), (4, 50, 7, 100)),
        ((4, 250, 1000, 50), (3, 200, 900, 40), (5, 251, 1100, 60)),
        ((250, 100, 10, 2), (249, 80, 6, 1)),
    )
    assert interpret(boundary, edges, group, expr) == manual(*boundary) == ((7, 2, 24640),)
    print("Passed generated cases, size bounds and exact-fit delivery checks")


if __name__ == "__main__":
    main()
