"""Contract checks and two independent ways to price elapsed parcel time."""

from itertools import product
from operator import add, eq, gt, mul, sub
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


TESTS = {">": gt, "==": eq}
MATH = {"+": add, "-": sub, "*": mul}


def within(x, width):
    return type(x) is int and 0 <= x < width


def shape(expr, sources, syntax):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    syntax.add(op)
    if op == "col":
        assert within(a, 3) and within(b, 4)
        sources.add(a)
        return 1, 1, 1
    assert op in MATH
    n, d, x = shape(a, sources, syntax)
    m, e, y = shape(b, sources, syntax)
    return 1 + n + m, 1 + max(d, e), x * y if op == "*" else x + y


def validate(seed, n):
    query = generate(seed, n)
    assert type(query) is tuple and len(query) == 4
    tables, edges, group, expr = query
    assert type(tables) is tuple and len(tables) == 3
    for table, size in zip(tables, ((n + 3) // 4, n, (n + 1) // 2)):
        assert type(table) is tuple and len(table) == size
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    assert type(edges) is tuple and len(edges) == 2
    for i, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert within(p, i) and within(a, 4) and within(b, 4)
        assert type(op) is str and op in TESTS
    assert {edge[2] for edge in edges} == set(TESTS)
    assert within(group, 4) and group == 0
    sources, syntax = set(), set()
    nodes, depth, terms = shape(expr, sources, syntax)
    assert nodes <= 95 and depth <= 32 and terms == 10
    assert sources == {0, 1, 2} and syntax == {"col", "+", "-", "*"}
    slots, batches, traces = tables
    assert {s[3] for s in slots} == {t[0] for t in traces}
    for day, close, leave, run in slots:
        assert 1 <= day <= 7 and (day - 1) * 1440 <= close < leave < day * 1440
        assert leave - close >= 10
    assert all(0 <= first < last < 10080 and a > 0 and b > 0
               for last, first, a, b in batches)
    assert all(drift >= -3 and drive > 0 and unload > 0
               for _, drift, drive, unload in traces)
    assert query == generate(seed, n)
    return query


def read(node, rows):
    if type(node) is int:
        return node
    op, x, y = node
    if op == "col":
        return rows[x][y]
    return MATH[op](read(x, rows), read(y, rows))


def tiny(query):
    tables, edges, group, expr = query
    assert max(map(len, tables)) <= 30
    totals = {}
    for rows in product(*tables):
        accepted = all(TESTS[op](rows[p][a], rows[i][b])
                       for i, (p, a, op, b) in enumerate(edges, 1))
        (day, lock, pickup, run), (last, first, a, b), (route, late, road, dock) = rows
        assert accepted == (last < lock and run == route)
        if accepted:
            # Follow both lots independently from packing to the hub scan.
            actual_pickup = pickup + late
            early_wait = actual_pickup - first
            late_wait = actual_pickup - last
            expected = a * (early_wait + road + dock) + b * (late_wait + road + dock)
            assert rows[0][group] == day
            assert read(expr, rows) == expected > 0
            visits, minutes = totals.get(day, (0, 0))
            totals[day] = visits + 1, minutes + expected
    return tuple((day, *totals[day]) for day in sorted(totals))


def main():
    for n in (1, 7, 13, 29):
        for seed in (1, 7, 42, 101):
            result = tiny(validate(seed, n))
            assert len(result) == min(7, (n + 3) // 4)
    # A booking exactly at 600 misses Monday. Both Monday traces count.
    fixture = (
        ((1, 600, 620, 7), (2, 2040, 2055, 8)),
        ((585, 555, 2, 1), (600, 570, 1, 1), (2055, 2010, 1, 2)),
        ((7, -2, 15, 7), (8, 0, 20, 5), (7, -2, 15, 7), (9, 3, 18, 4)),
    )
    assert tiny((fixture, *generate(2, 1)[1:])) == ((1, 2, 450), (2, 2, 7535))
    validate(99, 8192)
    print("All contract, reproducibility, boundary and direct arithmetic checks passed.")


if __name__ == "__main__":
    main()
