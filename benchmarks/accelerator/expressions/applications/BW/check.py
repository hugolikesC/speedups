"""Test the declared joins against direct, tiny scheduling calculations."""

import sys
from itertools import product
from math import prod
from operator import eq, ge, gt, le, lt, ne
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def shape(expr, width):
    if type(expr) is int:
        assert abs(expr) <= 1000000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < width
        assert type(b) is int and 0 <= b < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    na, da, ta = shape(a, width)
    nb, db, tb = shape(b, width)
    return na + nb + 1, 1 + max(da, db), ta * tb if op == "*" else ta + tb


def validate(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 4
    assert result == generate(seed, n)
    tables, edges, group, expr = result
    assert type(tables) is tuple and 3 <= len(tables) <= 6
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    assert type(group) is int and 0 <= group < 4
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1000000 for x in row)
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert type(p) is int and 0 <= p < child
        assert type(a) is int and 0 <= a < 4
        assert type(b) is int and 0 <= b < 4
        assert type(op) is str and op in ("<", "<=", "==", "!=", ">", ">=", "*")
    assert {edge[2] for edge in edges} == {">=", "==", "<="}
    nodes, depth, terms = shape(expr, len(tables))
    assert nodes <= 95 and depth <= 32 and terms <= 16
    slots, jobs, crews, lots = tables
    expected_sizes = n, (3 * n + 3) // 4, (n + 19) // 20, (n + 7) // 8
    assert tuple(map(len, tables)) == expected_sizes
    assert len({(day, crew) for day, _, crew, _ in slots}) == n
    assert all(week == day // 5 and 0 <= day < 20 for day, week, _, _ in slots)
    assert {slot[2] for slot in slots} == {crew[0] for crew in crews}
    biggest = max(row[1] for row in jobs)
    assert all(setup + biggest * step <= 480 for _, _, setup, step in crews)
    assert all(0 <= rebate < price for _, price, rebate, _ in lots)
    return result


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


def declared(tables, edges, group, expr):
    assert prod(map(len, tables)) <= 10000
    compare = {"==": eq, "!=": ne, ">=": ge, "<=": le, ">": gt, "<": lt}
    summary = {}
    for rows in product(*tables):
        if all(op == "*" or compare[op](rows[p][a], rows[i][b])
               for i, (p, a, op, b) in enumerate(edges, 1)):
            label = rows[0][group]
            count, total = summary.get(label, (0, 0))
            summary[label] = count + 1, total + value(expr, rows)
    return summary


def schedule(tables):
    slots, jobs, crews, lots = tables
    rates = {crew: (pay, setup, step) for crew, pay, setup, step in crews}
    summary = {}
    for day, week, team, rental in slots:
        pay, setup, step = rates[team]
        for ready, quantity, contract, penalty in jobs:
            if ready > day:
                continue
            fixed = rental + pay * setup + (day - ready) * penalty
            for available, price, rebate, shipping in lots:
                if quantity > available:
                    continue
                per_panel = pay * step + price - rebate
                margin = contract - fixed - shipping - quantity * per_panel
                count, total = summary.get(week, (0, 0))
                summary[week] = count + 1, total + margin
    return summary


def main():
    for seed in (0, 1, 17, 95):
        for n in (1, 2, 7, 13, 23, 29):
            args = validate(seed, n)
            assert declared(*args) == schedule(args[0])
    _, edges, group, expr = validate(5, 8192)
    boundary = (
        ((4, 0, 7, 1000), (5, 1, 7, 1000), (6, 1, 7, 1000)),
        ((5, 10, 183000, 2000),),
        ((7, 200, 50, 10), (8, 300, 50, 10)),
        ((10, 15000, 100, 2000), (8, 14500, 50, 1500)),
    )
    assert declared(boundary, edges, group, expr) == schedule(boundary) == {1: (2, 0)}
    assert generate(17, 23) != generate(95, 23)
    for n in (0, 8193, True):
        try:
            generate(1, n)
        except ValueError:
            continue
        raise AssertionError("Invalid slot count accepted")
    print("OK")


if __name__ == "__main__":
    main()
