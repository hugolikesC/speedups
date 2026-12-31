"""Compare small quote grids against the independent booking calculation."""

import sys
from itertools import product
from math import prod
from operator import eq, le
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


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
    assert op in ("+", "-", "*")
    na, da, ta = shape(a, count)
    nb, db, tb = shape(b, count)
    return 1 + na + nb, 1 + max(da, db), ta * tb if op == "*" else ta + tb


def validate(seed, n):
    data = generate(seed, n)
    assert data == generate(seed, n)
    assert type(data) is tuple and len(data) == 4
    tables, edges, group, expr = data
    assert type(tables) is tuple and len(tables) == 5
    assert len(tables[0]) == n
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    assert type(group) is int and group == 3
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for i, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        parent, a, op, b = edge
        assert type(parent) is int and 0 <= parent < i
        assert type(a) is int and type(b) is int and 0 <= a < 4 and 0 <= b < 4
        assert type(op) is str
    assert {edge[2] for edge in edges} == {"<=", "=="}
    nodes, depth, terms = shape(expr, len(tables))
    assert nodes <= 95 and depth <= 32 and terms == 9
    requests, rooms, carts, depots, grants = tables
    for keyed in (rooms, carts, depots, grants):
        assert len({row[0] for row in keyed}) == len(keyed)
    assert all(0 < loans <= people and blocks > 0 for people, loans, blocks, _ in requests)
    assert {r[3] for r in requests} <= {g[0] for g in grants}
    assert {c[1] for c in carts} <= {d[0] for d in depots}
    return data


def evaluate(node, rows):
    if type(node) is int:
        return node
    op, left, right = node
    if op == "col":
        return rows[left][right]
    a, b = evaluate(left, rows), evaluate(right, rows)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    return a * b


def interpret(tables, edges, group, expr):
    assert prod(map(len, tables)) <= 4096
    predicates = {"==": eq, "<=": le}
    values = {}
    for rows in product(*tables):
        if all(predicates[op](rows[p][a], rows[i][b])
               for i, (p, a, op, b) in enumerate(edges, 1)):
            key = rows[0][group]
            n, total = values.get(key, (0, 0))
            values[key] = n + 1, total + evaluate(expr, rows)
    return tuple((key, *values[key]) for key in sorted(values))


def quote(tables):
    requests, rooms, carts, depots, grants = tables
    service = {key: (out + back, prep) for key, out, back, prep in depots}
    funding = {key: (flat, seat, loan) for key, flat, seat, loan in grants}
    offers = {}
    for people, loans, blocks, programme in requests:
        flat, seat, loan = funding[programme]
        for _, seats, rate, setup in rooms:
            if seats < people:
                continue
            for _, depot, ready, hire in carts:
                if ready < loans:
                    continue
                delivery, prep = service[depot]
                fixed = delivery + setup + ready * prep - flat - people * seat
                recurring = rate + hire * ready - loan * loans
                offers.setdefault(programme, []).append(fixed + blocks * recurring)
    return tuple((p, len(v), sum(v)) for p, v in sorted(offers.items()))


def main():
    for seed in (1, 7, 83941):
        for n in (1, 5, 33, 49, 97):
            data = validate(seed, n)
            assert interpret(*data) == quote(data[0])

    # Exact capacity qualifies. A missing seat or laptop excludes a booking.
    # Two providers yield opposite differences under programme 7.
    fixture = (
        ((10, 8, 2, 7), (9, 9, 2, 7), (11, 7, 2, 9), (10, 8, 2, 5),
         (10, 8, 2, 3), (10, 8, 2, 3)),
        ((11, 10, 100, 50), (12, 9, 120, 90)),
        ((100, 8, 8, 10), (101, 42, 8, 10), (102, 8, 7, 10)),
        ((42, 50, 50, 5), (8, 70, 70, 5)),
        ((7, 310, 10, 10), (5, 350, 10, 10), (9, 200, 10, 10), (3, 200, 10, 10)),
    )
    expected = ((3, 4, 440), (5, 2, -80), (7, 2, 0))
    assert quote(fixture) == expected
    assert interpret(fixture, *data[1:]) == expected
    validate(19, 8192)


if __name__ == "__main__":
    main()
