"""Verify the workload contract and compare against itemized rental quotes."""

import sys
from itertools import product
from math import prod
from operator import eq, ge, le
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def dimensions(node):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 1
    assert type(node) is tuple and len(node) == 3
    op, x, y = node
    assert type(op) is str
    if op == "col":
        assert type(x) is int and type(y) is int and 0 <= x < 4 and 0 <= y < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    nx, dx, tx = dimensions(x)
    ny, dy, ty = dimensions(y)
    return nx + ny + 1, 1 + max(dx, dy), tx * ty if op == "*" else tx + ty


def evaluate(node, rows):
    if type(node) is int:
        return node
    op, x, y = node
    if op == "col":
        return rows[x][y]
    left, right = evaluate(x, rows), evaluate(y, rows)
    if op == "*":
        return left * right
    return left + right if op == "+" else left - right


def invoice(rows):
    (output, rent, mass, model), (distance, needed, days, budget), plan, courier = rows
    admin, covered, premium, deposit = plan
    base, limit, km_rate, kg_rate = courier
    if output < needed or mass > limit or covered != model:
        return None
    balance = budget - rent * days
    balance -= admin + deposit + premium * days
    for _ in range(2):
        balance -= base + kg_rate * mass + km_rate * distance
    return model, balance


def check_small(tables, edges, group, expr):
    assert prod(map(len, tables)) <= 20_000
    compare = {">=": ge, "<=": le, "==": eq}
    totals = {}
    for rows in product(*tables):
        quote = invoice(rows)
        accepted = all(compare[op](rows[p][a], rows[i][b])
                       for i, (p, a, op, b) in enumerate(edges, 1))
        assert accepted == (quote is not None)
        if accepted:
            label, balance = rows[0][group], evaluate(expr, rows)
            assert (label, balance) == quote
            count, total = totals.get(label, (0, 0))
            totals[label] = count + 1, total + balance
    return totals


def validate(seed, n):
    batch = generate(seed, n)
    assert type(batch) is tuple and len(batch) == 4
    assert generate(seed, n) == batch
    tables, edges, group, expr = batch
    assert type(tables) is tuple and len(tables) == 4
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= 16384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and 0 <= x <= 1_000_000 for x in row)
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for i, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        parent, a, op, b = edge
        assert type(parent) is int and 0 <= parent < i
        assert type(a) is int and type(b) is int and 0 <= a < 4 and 0 <= b < 4
        assert type(op) is str
    assert {edge[2] for edge in edges} == {"==", ">=", "<="}
    assert type(group) is int and group == 3
    nodes, depth, terms = dimensions(expr)
    assert nodes <= 95 and depth <= 32 and terms == 8
    units, briefs, plans, couriers = tables
    assert len(units) == (n + 7) // 8 and len(briefs) == n
    assert (n + 47) // 48 <= len(plans) <= 2 * ((n + 47) // 48)
    assert len(couriers) == (n + 95) // 96
    assert {u[3] for u in units} == {p[1] for p in plans}
    if n <= 97:
        check_small(*batch)
    return edges, group, expr


def main():
    for seed in (0, 1, 7, 81):
        for n in (1, 11, 49, 97):
            validate(seed, n)
    edges, group, expr = validate(29, 8192)

    # Both limits tie. Two duplicate units meet two budgets around 55,000 cents.
    trial = (
        ((4000, 10000, 15, 7),) * 2 + ((3999, 10000, 15, 8), (4000, 10000, 16, 8)),
        ((10, 4000, 2, 60000), (10, 4000, 2, 50000)),
        ((500, 7, 1000, 26000), (500, 8, 1000, 26000)),
        ((1500, 15, 100, 50),),
    )
    assert check_small(trial, edges, group, expr) == {7: (4, 0)}
    print("Passed 16 direct comparisons, a tie and cancellation test and n=8192 generation.")


if __name__ == "__main__":
    main()
