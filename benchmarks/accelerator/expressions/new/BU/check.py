"""Contract checks and independent calculations for small excursion catalogues."""

import sys
from itertools import product
from math import prod
from operator import eq, ge, gt
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def inspect(expr):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1, set()
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < 4
        assert type(b) is int and 0 <= b < 4
        return 1, 1, 1, {a}
    assert op in ("+", "-", "*")
    na, da, ta, ma = inspect(a)
    nb, db, tb, mb = inspect(b)
    terms = ta * tb if op == "*" else ta + tb
    return 1 + na + nb, 1 + max(da, db), terms, ma | mb


def validate(seed, n):
    args = generate(seed, n)
    assert type(args) is tuple and len(args) == 4
    assert args == generate(seed, n)
    tables, edges, group, expr = args
    assert type(tables) is tuple and len(tables) == 4
    assert tuple(map(len, tables)) == ((n + 11) // 12, n, (n + 63) // 64, (n + 47) // 48)
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= 16_384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        parent, a, op, b = edge
        assert type(parent) is int and 0 <= parent < child
        assert type(a) is type(b) is int and 0 <= a < 4 and 0 <= b < 4
        assert type(op) is str
    assert {edge[2] for edge in edges} == {"==", ">", ">="}
    assert type(group) is int and group == 0
    nodes, depth, terms, used = inspect(expr)
    assert nodes <= 95 and depth <= 32 and terms == 8 and used == set(range(4))
    services, parties, afternoon, morning = tables
    trips = {trip for _, trip, _, _ in services}
    assert len(trips) == len(services) and trips == {party[3] for party in parties}
    assert all(0 < gate < depart < 1440 for _, _, gate, depart in services)
    assert all(adults >= 1 and children >= 0 for _, adults, children, _ in parties)
    for tour in (afternoon, morning):
        assert all(0 < start < back < ready < 1440 for _, start, back, ready in tour)
    assert all(ready >= back + 45 for _, _, back, ready in morning)
    return args


def value(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    x, y = value(a, rows), value(b, rows)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    return x * y


def interpret(tables, edges, group, expr):
    assert prod(map(len, tables)) <= 4096
    predicate = {"==": eq, ">": gt, ">=": ge}
    totals = {}
    for rows in product(*tables):
        if all(predicate[op](rows[p][a], rows[i][b])
               for i, (p, a, op, b) in enumerate(edges, 1)):
            key = rows[0][group]
            count, minutes = totals.get(key, (0, 0))
            totals[key] = count + 1, minutes + value(expr, rows)
    return tuple((k, *totals[k]) for k in sorted(totals))


def itineraries(tables):
    services, parties, afternoon, morning = tables
    coach = {trip: (route, gate, depart) for route, trip, gate, depart in services}
    by_route = {}
    for _, adults, children, trip in parties:
        route, gate, depart = coach[trip]
        for _, _, _, free in morning:
            for _, briefing, _, ready in afternoon:
                if free > briefing or ready >= gate:
                    continue
                # Elapsed time after lunch, excluding the whole afternoon tour.
                waiting = (depart - free) - (ready - briefing)
                by_route.setdefault(route, []).append(waiting * (adults + children))
    return tuple((r, len(v), sum(v)) for r, v in sorted(by_route.items()))


def main():
    for seed in (-9, 1, 352):
        for n in (1, 8, 13, 49, 65, 73):
            args = validate(seed, n)
            assert interpret(*args) == itineraries(args[0])

    # Simultaneous briefing is allowed. Arrival at gate closure is too late.
    # Two distinct excursions release their passengers at the same minute.
    fixed = (
        ((8, 12, 990, 1000), (4, 21, 991, 1001), (5, 22, 989, 998)),
        ((1, 1, 1, 12), (2, 2, 1, 21), (3, 1, 0, 22), (4, 1, 0, 12)),
        ((11, 780, 980, 990), (12, 780, 979, 989)),
        ((20, 530, 730, 780), (21, 515, 724, 779),
         (22, 530, 726, 781), (23, 500, 725, 780)),
    )
    expected = ((4, 6, 213), (8, 6, 102))
    assert itineraries(fixed) == expected
    assert interpret(fixed, *args[1:]) == expected
    validate(74, 8192)


if __name__ == "__main__":
    main()
