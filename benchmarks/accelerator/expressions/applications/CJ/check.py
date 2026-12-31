"""Validate the schema and independently price small shipment choices."""

import os
import sys
from itertools import product
from math import prod
from operator import eq, le, lt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


def inspect(expr):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < 4
        assert type(b) is int and 0 <= b < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    na, da, ta = inspect(a)
    nb, db, tb = inspect(b)
    return 1 + na + nb, 1 + max(da, db), ta * tb if op == "*" else ta + tb


def shape(batch, n):
    assert type(batch) is tuple and len(batch) == 4
    tables, edges, group, expr = batch
    assert type(tables) is tuple and len(tables) == 4
    assert len(tables[0]) == n
    assert len(tables[1]) == (n + 127) // 128
    assert len(tables[2]) == (n + 255) // 256
    assert len(tables[2]) <= len(tables[3]) <= 3 * len(tables[2])
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= 16384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    assert type(group) is int and group == 0
    assert type(edges) is tuple and len(edges) == 3
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        parent, a, op, b = edge
        assert type(parent) is int and 0 <= parent < child
        assert type(a) is int and type(b) is int and 0 <= a < 4 and 0 <= b < 4
        assert type(op) is str and op in ("<=", "<", "==")
    assert {edge[2] for edge in edges} == {"<=", "<", "=="}
    nodes, depth, terms = inspect(expr)
    assert nodes <= 95 and depth <= 32 and terms <= 16
    assert {row[1] for row in tables[2]} == {row[0] for row in tables[3]}
    assert all(ready > close for close, ready, _, _ in tables[1])
    assert all(delivery > close for close, _, delivery, _ in tables[2])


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
    assert op == "*"
    return x * y


def literal(batch):
    tables, edges, group, expr = batch
    assert prod(map(len, tables)) <= 12_000
    ops = {"==": eq, "<": lt, "<=": le}
    totals = {}
    for rows in product(*tables):
        if all(ops[op](rows[p][a], rows[c][b]) for c, (p, a, op, b) in enumerate(edges, 1)):
            key = rows[0][group]
            count, total = totals.get(key, (0, 0))
            totals[key] = count + 1, total + evaluate(expr, rows)
    return tuple((key, *totals[key]) for key in sorted(totals))


def manual(tables):
    cartons, shuttles, departures, offers = tables
    lines = {}
    for line, packed, kg, budget in cartons:
        for close, ready, fee, local in shuttles:
            if packed > close:
                continue
            remaining = budget - fee - kg * local
            for gate, run, delivered, handling in departures:
                if ready >= gate:
                    continue
                balance = remaining - handling - (delivered - packed)
                for quoted, booking, rate, credit in offers:
                    if quoted == run:
                        lines.setdefault(line, []).append(balance - booking - kg * rate + credit)
    return tuple((line, len(v), sum(v)) for line, v in sorted(lines.items()))


def main():
    for seed in (0, 1, 71, 313):
        for n in (1, 4, 25, 129, 257, 8192):
            batch = generate(seed, n)
            assert batch == generate(seed, n)
            shape(batch, n)
            if n <= 257:
                assert literal(batch) == manual(batch[0])

    # Packing exactly at closing qualifies. A tied hub transfer does not.
    _, edges, group, expr = generate(0, 1)
    boundary = (
        ((7, 400, 4, 1000), (7, 401, 4, 1000), (4, 400, 4, 537), (5, 400, 4, 74)),
        ((400, 460, 50, 3),),
        ((460, 1, 660, 25), (465, 2, 665, 25)),
        ((1, 100, 25, 15), (2, 100, 25, 15), (2, 100, 25, 15)),
    )
    expected = ((4, 2, 0), (5, 2, -926), (7, 2, 926))
    assert literal((boundary, edges, group, expr)) == manual(boundary) == expected
    print("24 generated batches and the cutoff boundary case passed")


if __name__ == "__main__":
    main()
