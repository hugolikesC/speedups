"""Verify the query against direct accounting for three disjoint operating modes."""

import os
import sys
from itertools import product
from math import prod
from operator import eq, gt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


def shape(node, tables):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 1
    assert type(node) is tuple and len(node) == 3
    op, a, b = node
    assert type(op) is str
    if op == "col":
        assert type(a) is type(b) is int and 0 <= a < 3 and 0 <= b < 4
        tables.add(a)
        return 1, 1, 1
    assert op in ("+", "-", "*")
    na, da, wa = shape(a, tables)
    nb, db, wb = shape(b, tables)
    return na + nb + 1, max(da, db) + 1, wa * wb if op == "*" else wa + wb


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, left, right = expr
    if op == "col":
        return rows[left][right]
    x, y = evaluate(left, rows), evaluate(right, rows)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    return x * y


def interpret(tables, edges, group, expr):
    assert prod(map(len, tables)) <= 2048
    predicate = {"==": eq, ">": gt}
    results = {}
    for rows in product(*tables):
        if all(predicate[op](rows[p][a], rows[i][b])
               for i, (p, a, op, b) in enumerate(edges, 1)):
            label = rows[0][group]
            count, total = results.get(label, (0, 0))
            results[label] = count + 1, total + evaluate(expr, rows)
    return tuple((k, *results[k]) for k in sorted(results))


def direct(tables):
    packs, recorders, plans = tables
    balances = {}
    for due, charge, mount, wh in packs:
        for idle, active, radio, connector in recorders:
            if mount != connector:
                continue
            for minutes, days, minimum, sending in plans:
                if days >= due:
                    continue
                remaining = 24 * 60 - minutes - sending
                spent = (remaining * idle + minutes * active + sending * radio) * days * 60
                initial = wh * 3_600_000 * charge // 100
                retained = wh * 3_600_000 * minimum // 100
                balances.setdefault(mount, []).append(initial - spent - retained)
    return tuple((k, len(v), sum(v)) for k, v in sorted(balances.items()))


def check(seed, n):
    case = generate(seed, n)
    assert type(case) is tuple and len(case) == 4 and case == generate(seed, n)
    tables, edges, group, expr = case
    assert type(tables) is tuple and len(tables) == 3
    lengths = (n, max(1, 2 * n // 3), max(1, n // 4))
    for rows, length in zip(tables, lengths):
        assert type(rows) is tuple and len(rows) == length
        for row in rows:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and 0 <= v <= 1_000_000 for v in row)
    assert all(1 <= due and 0 < charge <= 100 and wh > 0 for due, charge, _, wh in tables[0])
    assert all(0 < idle < recording < radio for idle, recording, radio, _ in tables[1])
    assert all(r + s <= 1440 and d > 0 and 0 <= floor <= 100 for r, d, floor, s in tables[2])

    assert type(edges) is tuple and len(edges) == 2
    for i, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert type(p) is type(a) is type(b) is int and type(op) is str
        assert 0 <= p < i and 0 <= a < 4 and 0 <= b < 4
    assert edges == ((0, 2, "==", 3), (0, 0, ">", 1))
    assert type(group) is int and group == 2
    sources = set()
    size, depth, terms = shape(expr, sources)
    assert sources == {0, 1, 2}
    assert size <= 95 and depth <= 32 and terms <= 16
    if n <= 20:
        assert interpret(*case) == direct(tables)


def boundaries():
    _, edges, group, expr = generate(1, 1)
    packs = ((2, 20, 1, 21), (2, 25, 1, 21), (2, 30, 1, 21), (1, 100, 1, 21))
    devices = ((50, 650, 1850, 1),) * 2 + ((50, 700, 2000, 2),)
    plans = ((60, 1, 15, 10), (60, 2, 15, 10))
    tables = (packs, devices, plans)
    assert direct(tables) == interpret(tables, edges, group, expr) == ((1, 6, 0),)


if __name__ == "__main__":
    for seed in (1, 2, 31, 987):
        for n in (1, 3, 8, 20):
            check(seed, n)
    check(11, 8192)
    boundaries()
