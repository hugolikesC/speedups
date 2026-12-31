"""Validate the schema and reconcile tiny schedules with direct route quotes."""

import sys
from itertools import product
from math import prod
from operator import add, eq, ge, mul, sub
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def shape(node):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 1
    assert type(node) is tuple and len(node) == 3
    op, a, b = node
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < 4
        assert type(b) is int and 0 <= b < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    na, da, ta = shape(a)
    nb, db, tb = shape(b)
    return 1 + na + nb, 1 + max(da, db), ta * tb if op == "*" else ta + tb


def checked(seed, n):
    case = generate(seed, n)
    assert type(case) is tuple and len(case) == 4 and case == generate(seed, n)
    tables, edges, group, expr = case
    assert type(tables) is tuple and len(tables) == 4
    for table, scale in zip(tables, (1, 128, 96, 512)):
        assert type(table) is tuple and len(table) == (n + scale - 1) // scale
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    assert type(group) is int and group == 0
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert all(type(k) is int for k in (p, a, b))
        assert 0 <= p < child and 0 <= a < 4 and 0 <= b < 4
        assert type(op) is str
    assert {edge[2] for edge in edges} == {">=", "=="}
    nodes, depth, terms = shape(expr)
    assert nodes <= 95 and depth <= 32 and terms == 9
    codes = {row[3] for row in tables[3]}
    assert len(codes) == len(tables[3])
    assert all(code in codes and gate < arrival for arrival, code, gate, _ in tables[1])
    return case


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    return {"+": add, "-": sub, "*": mul}[op](evaluate(a, rows), evaluate(b, rows))


def reconcile(tables, edges, group, expr):
    assert prod(map(len, tables)) <= 4096
    comparisons = {">=": ge, "==": eq}
    totals = {}
    for rows in product(*tables):
        tier, due, kg, allowance = rows[0]
        arrival, code, gate, extra = rows[1]
        ready, fee, rate, credit = rows[2]
        base, price, storage, tariff = rows[3]
        matches = all(
            comparisons[op](rows[p][a], rows[c][b])
            for c, (p, a, op, b) in enumerate(edges, 1)
        )
        assert matches == (ready <= gate and arrival <= due and code == tariff)
        if matches:
            inbound = fee + kg * rate - credit
            outbound = base + kg * price + extra
            held = kg * (gate - ready)
            margin = 1000 * (allowance - inbound - outbound) - storage * held
            assert rows[0][group] == tier and evaluate(expr, rows) == margin
            count, total = totals.get(tier, (0, 0))
            totals[tier] = (count + 1, total + margin)
    return totals


def check():
    for seed in (1, 17, 119):
        for n in (1, 25, 145, 289):
            assert reconcile(*checked(seed, n))
    _, edges, group, expr = checked(51, 8192)
    # Exact deadlines qualify. Both a one-minute miss and a wrong tariff fail.
    tables = (
        ((2, 720, 2, 500), (1, 719, 2, 500), (0, 755, 2, 300)),
        ((720, 9, 600, 40),),
        ((600, 100, 5, 0), (600, 100, 5, 0), (601, 100, 5, 0), (590, 150, 10, 10)),
        ((200, 10, 30, 9), (1, 1, 1, 8)),
    )
    assert reconcile(tables, edges, group, expr) == {0: (3, -260_600), 2: (3, 339_400)}


if __name__ == "__main__":
    check()
    print("All parcel schedule checks passed")
