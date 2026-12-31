"""Check the query against separately priced maintenance options."""

import operator
import sys
from itertools import product
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def shape(node):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 1, set()
    assert type(node) is tuple and len(node) == 3
    op, a, b = node
    assert type(op) is str
    if op == "col":
        assert type(a) is type(b) is int and 0 <= a < 4 and 0 <= b < 4
        return 1, 1, 1, {a}
    assert op in ("+", "-", "*")
    na, da, ta, ca = shape(a)
    nb, db, tb, cb = shape(b)
    terms = ta * tb if op == "*" else ta + tb
    return na + nb + 1, max(da, db) + 1, terms, ca | cb


def value(node, rows):
    if type(node) is int:
        return node
    op, a, b = node
    if op == "col":
        return rows[a][b]
    x, y = value(a, rows), value(b, rows)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    return x * y


def query(tables, edges, group, expr):
    assert prod(map(len, tables)) <= 20_000
    tests = {"==": operator.eq, ">=": operator.ge}
    results = {}
    for rows in product(*tables):
        if all(tests[op](rows[p][a], rows[i][b])
               for i, (p, a, op, b) in enumerate(edges, 1)):
            results.setdefault(rows[0][group], []).append(value(expr, rows))
    return tuple((k, len(row), sum(row)) for k, row in sorted(results.items()))


def price_options(tables):
    jobs, bays, staff, kits = tables
    results = {}
    for family, due, work, budget in jobs:
        for kind, price, extra, credit in kits:
            if family != kind:
                continue
            duration = work + extra
            for slot, _, setup, rent in bays:
                if slot > due:
                    continue
                for available, _, wage, callout in staff:
                    if available == slot:
                        invoice = price + setup + rent * duration + callout + wage * duration
                        count, margin = results.get(family, (0, 0))
                        results[family] = count + 1, margin + budget + credit - invoice
    return tuple((k, *results[k]) for k in sorted(results))


def check(seed, n):
    job = generate(seed, n)
    assert type(job) is tuple and len(job) == 4 and job == generate(seed, n)
    tables, edges, group, expr = job
    assert type(tables) is tuple and len(tables) == 4
    assert tuple(map(len, tables)) == (n, n, (3 * n + 3) // 4, (n + 3) // 4)
    for table in tables:
        assert type(table) is tuple and 0 < len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    assert type(edges) is tuple and edges == ((0, 1, ">=", 0), (1, 0, "==", 0), (0, 0, "==", 0))
    for i, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert type(p) is type(a) is type(b) is int and type(op) is str
        assert 0 <= p < i and 0 <= a < 4 and 0 <= b < 4
    assert type(group) is int and group == 0
    nodes, depth, terms, sources = shape(expr)
    assert nodes <= 95 and depth <= 32 and terms == 9 and sources == set(range(4))

    jobs, bays, staff, kits = tables
    assert max(j[2] for j in jobs) + max(k[2] for k in kits) <= 120
    assert {j[0] for j in jobs} <= {k[0] for k in kits}
    assert {s[0] for s in staff} <= {b[0] for b in bays}
    if n <= 17:
        assert query(*job) == price_options(tables)
    return edges, group, expr


def main():
    for seed in (1, 9, 47):
        for n in (1, 4, 13, 17):
            check(seed, n)
    schema = check(32, 8192)

    # Two technicians on the deadline give margins of -300 and +300.
    small = (
        ((7, 1, 50, 7600), (8, 0, 60, 7000)),
        ((1, 0, 500, 12), (2, 1, 400, 10)),
        ((1, 2, 68, 200), (1, 1, 58, 200), (2, 3, 90, 500)),
        ((7, 3000, 10, 600), (8, 3500, 0, 0)),
    )
    assert query(small, *schema) == price_options(small) == ((7, 2, 0),)
    print("All schedule, query and generation checks passed.")


if __name__ == "__main__":
    main()
