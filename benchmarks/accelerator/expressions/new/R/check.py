"""Compare the declared join and expression with a small workshop quote book."""

import operator
import random
import sys
from itertools import product
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def dimensions(node):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 1, set()
    assert type(node) is tuple and len(node) == 3
    op, a, b = node
    assert type(op) is str
    if op == "col":
        assert type(a) is type(b) is int and 0 <= a < 6 and 0 <= b < 4
        return 1, 1, 1, {a}
    assert op in ("+", "-", "*")
    n, d, t, x = dimensions(a)
    m, h, u, y = dimensions(b)
    return n + m + 1, max(d, h) + 1, (t * u if op == "*" else t + u), x | y


def checked(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 4
    assert generate(seed, n) == result
    tables, edges, group, expr = result
    assert type(tables) is tuple and len(tables) == 6
    assert tuple(map(len, tables)) == (n, (n+2)//3, n, (n+1)//2, (n+1)//2, (n+3)//4)
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= 16384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
    assert type(edges) is tuple and len(edges) == 5
    for i, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert type(p) is type(a) is type(b) is int
        assert 0 <= p < i and 0 <= a < 4 and 0 <= b < 4
        assert type(op) is str
    assert {edge[2] for edge in edges} == {"==", "<="}
    assert type(group) is int and group == 0
    nodes, depth, terms, sources = dimensions(expr)
    assert nodes <= 95 and depth <= 32 and terms == 13 and sources == set(range(6))
    return result


def value(expr, chosen):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return chosen[a][b]
    x, y = value(a, chosen), value(b, chosen)
    return x + y if op == "+" else x - y if op == "-" else x * y


def declared(tables, edges, group, expr):
    assert prod(map(len, tables)) <= 20000
    predicates = {"==": operator.eq, "<=": operator.le}
    groups = {}
    for rows in product(*tables):
        if all(predicates[op](rows[p][a], rows[i][b]) for i, (p, a, op, b) in enumerate(edges, 1)):
            label = rows[0][group]
            count, total = groups.get(label, (0, 0))
            groups[label] = count + 1, total + value(expr, rows)
    return groups


def invoices(tables):
    orders, bodies, clusters, mechs, levers, kits = tables
    groups = {}
    for hub, run, rate, base in orders:
        for length, per_unit, wire, cut in kits:
            if length < run:
                continue
            quote = base + per_unit * run + wire + rate * cut
            for shell, spline, body, fit in bodies:
                if shell != hub:
                    continue
                for teeth, mount, cassette, attach in clusters:
                    if mount != spline:
                        continue
                    for limit, pull, mech, align in mechs:
                        if limit < teeth:
                            continue
                        rear = body + cassette + mech + rate * (fit + attach + align)
                        for control, clamp, shifter, adjust in levers:
                            if control == pull:
                                count, total = groups.get(hub, (0, 0))
                                price = quote + rear + clamp + shifter + rate * adjust
                                groups[hub] = count + 1, total + price
    return groups


def main():
    initial = random.getstate()
    for seed in (0, 1, 7, 83):
        for n in (1, 3, 5, 8, 9):
            data = checked(seed, n)
            assert declared(*data) == invoices(data[0])

    _, edges, group, expr = checked(21, 8192)
    # Each table offers a tempting incompatible option. The matching cassette
    # occurs twice. Reach and available housing length are exact ties.
    example = (
        ((11, 18, 120, 3100), (99, 18, 120, 3100)),
        ((11, 3, 5000, 10), (24, 3, 3000, 15)),
        ((42, 3, 6500, 5), (42, 2, 6500, 5), (42, 3, 6500, 5)),
        ((42, 20, 8500, 20), (40, 20, 7000, 15)),
        ((20, 500, 3000, 10), (30, 0, 2700, 10)),
        ((18, 40, 500, 10), (17, 30, 500, 10)),
    )
    assert declared(example, edges, group, expr) == invoices(example) == {11: (2, 68840)}
    assert random.getstate() == initial


if __name__ == "__main__":
    main()
