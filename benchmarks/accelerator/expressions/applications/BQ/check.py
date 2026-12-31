"""Check the generated query against direct rail itinerary accounting."""

import sys
from itertools import product
from math import prod
from operator import eq, le
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def shape(expr, sources):
    if type(expr) is int:
        assert -1_000_000 <= expr <= 1_000_000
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
    na, da, ta = shape(a, sources)
    nb, db, tb = shape(b, sources)
    terms = ta * tb if op == "*" else ta + tb
    return na + nb + 1, 1 + max(da, db), terms


def validate(seed, n):
    batch = generate(seed, n)
    assert type(batch) is tuple and len(batch) == 4 and batch == generate(seed, n)
    tables, edges, group, expr = batch
    assert type(tables) is tuple and len(tables) == 4
    assert type(group) is int and group == 0
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= 16_384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -1_000_000 <= x <= 1_000_000 for x in row)
    feeders, parties, services, fares = tables
    assert len(feeders) == (n + 31) // 32 and len(parties) == n
    assert len(services) == (n + 79) // 80
    assert len(services) <= len(fares) <= 2 * len(services)
    assert all(ready > arrival for _, _, arrival, ready in feeders)
    feeder_ids = {row[1] for row in feeders}
    service_ids = {row[0] for row in services}
    assert len(feeder_ids) == len(feeders) and len(service_ids) == len(services)
    assert all(train in feeder_ids and adults > 0 and children >= 0
               for train, adults, children, _ in parties)
    assert service_ids == {row[0] for row in fares}
    assert all(0 <= depart < 1440 and ride > 0 for _, depart, ride, _ in services)
    assert all(adult == 2 * child for _, adult, child, _ in fares)
    assert type(edges) is tuple and len(edges) == 3
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        parent, a, op, b = edge
        assert type(parent) is int and 0 <= parent < child
        assert type(a) is type(b) is int and 0 <= a < 4 and 0 <= b < 4
        assert type(op) is str
    assert {e[2] for e in edges} == {"==", "<="}
    sources = set()
    nodes, depth, terms = shape(expr, sources)
    assert nodes <= 95 and depth <= 32 and terms <= 16
    assert sources == {0, 1, 2, 3}
    return batch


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


def exhaustive(tables, edges, group, expr):
    assert prod(map(len, tables)) <= 4096
    operators = {"==": eq, "<=": le}
    result = {}
    for choice in product(*tables):
        if all(operators[op](choice[p][a], choice[c][b])
               for c, (p, a, op, b) in enumerate(edges, 1)):
            route = choice[0][group]
            count, total = result.get(route, (0, 0))
            result[route] = count + 1, total + evaluate(expr, choice)
    return result


def itineraries(tables):
    feeders, parties, services, fares = tables
    stops = {train: (route, arrival, ready) for route, train, arrival, ready in feeders}
    result = {}
    for train, adults, children, credit in parties:
        route, arrival, ready = stops[train]
        for service, depart, ride, supplement in services:
            if depart < ready:
                continue
            for target, adult, child, fee in fares:
                if service != target:
                    continue
                bill = fee - credit
                for ticket in (adult,) * adults + (child,) * children:
                    bill += ticket + supplement
                    bill += 6 * ((depart + ride - arrival) + (depart - arrival))
                count, total = result.get(route, (0, 0))
                result[route] = count + 1, total + bill
    return result


def check():
    for seed in (0, 4, 63, 102):
        for size in (1, 8, 33, 97):
            batch = validate(seed, size)
            assert exhaustive(*batch) == itineraries(batch[0])
        validate(seed, 8192)

    # One train misses by a minute. Two identical parties just catch the
    # other one and each party's fare credit exactly offsets the cost.
    tables = (
        ((3, 10, 100, 107),),
        ((10, 1, 1, 3588),) * 2,
        ((0, 106, 50, 0), (1, 107, 60, 400)),
        ((0, 2000, 1000, 0), (1, 1200, 600, 100)),
    )
    _, edges, group, expr = generate(1, 1)
    assert exhaustive(tables, edges, group, expr) == itineraries(tables) == {3: (2, 0)}
    late = (((3, 10, 101, 108),), *tables[1:])
    assert exhaustive(late, edges, group, expr) == itineraries(late) == {}
    refund = (tables[0], ((10, 1, 1, 4000),), *tables[2:])
    assert exhaustive(refund, edges, group, expr) == itineraries(refund) == {3: (1, -412)}


if __name__ == "__main__":
    check()
    print("Input checks and independent itinerary comparisons passed.")
