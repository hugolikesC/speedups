"""Check the query grammar and compare tiny cases with a travel calculation."""

from itertools import product
from math import prod
from operator import add, eq, ge, mul, sub
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def bounded(value):
    return type(value) is int and -1_000_000 <= value <= 1_000_000


def inspect(expr, count):
    if type(expr) is int:
        assert bounded(expr)
        return 1, 1, 1, set()
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < count
        assert type(b) is int and 0 <= b < 4
        return 1, 1, 1, {a}
    assert op in ("+", "-", "*")
    na, da, ta, sa = inspect(a, count)
    nb, db, tb, sb = inspect(b, count)
    terms = ta * tb if op == "*" else ta + tb
    return 1 + na + nb, 1 + max(da, db), terms, sa | sb


def evaluate(node, rows):
    if type(node) is int:
        return node
    op, a, b = node
    if op == "col":
        return rows[a][b]
    return {"+": add, "-": sub, "*": mul}[op](evaluate(a, rows), evaluate(b, rows))


def exhaustive(tables, edges, group, expr):
    assert prod(map(len, tables)) <= 25_000
    comparisons = {">=": ge, "==": eq}
    result = {}
    for rows in product(*tables):
        if all(comparisons[op](rows[p][a], rows[i][b])
               for i, (p, a, op, b) in enumerate(edges, 1)):
            key = rows[0][group]
            n, total = result.get(key, (0, 0))
            result[key] = n + 1, total + evaluate(expr, rows)
    return result


def travel(tables):
    runs, parties, lodgings, history = tables
    hotels = {key: (walk, goal) for key, _, walk, goal in lodgings}
    report = {}
    for wave, cutoff, arrival, route in runs:
        departure = cutoff + 5
        ride = arrival - departure
        for key, checkout, _, people in parties:
            walk, goal = hotels[key]
            wait = departure - checkout - walk
            if wait < 5:
                continue
            for kind, planned, observed, unload in history:
                if kind == route:
                    elapsed = walk + wait + ride + observed - planned + unload
                    count, total = report.get(wave, (0, 0))
                    report[wave] = count + 1, total + people * (elapsed - goal)
    return report


def check(seed, n):
    job = generate(seed, n)
    assert type(job) is tuple and len(job) == 4
    assert job == generate(seed, n)
    tables, edges, group, expr = job
    assert type(tables) is tuple and len(tables) == 4
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= 16_384
        for row in table:
            assert type(row) is tuple and len(row) == 4 and all(map(bounded, row))
    assert type(group) is int and group == 0
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for i, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        parent, a, op, b = edge
        assert type(parent) is int and 0 <= parent < i
        assert type(a) is int and type(b) is int and 0 <= a < 4 and 0 <= b < 4
        assert type(op) is str and op in ("==", ">=")
    assert {edge[2] for edge in edges} == {"==", ">="}
    nodes, depth, terms, sources = inspect(expr, len(tables))
    assert nodes <= 95 and depth <= 32 and terms == 6 and sources == set(range(4))

    runs, parties, lodgings, history = tables
    assert len(runs) == (n + 23) // 24 and len(parties) == n
    assert len(lodgings) == (n + 119) // 120
    assert all(checkout + lodgings[key][2] == ready for key, checkout, ready, _ in parties)
    assert all(wave <= cutoff + 5 < wave + 30 for wave, cutoff, _, _ in runs)
    for route in {run[3] for run in runs}:
        assert sum(row[0] == route for row in history) == (n + 31) // 32
    if n <= 121:
        assert exhaustive(*job) == travel(tables)


def main():
    for seed in (0, 31, 407):
        for n in (1, 4, 25, 49, 121, 8192):
            check(seed, n)
    # The first party arrives exactly at cutoff. The other misses by a minute.
    # Two identical buses each give one early and one late arrival for party one.
    tables = (
        ((540, 545, 596, 2),) * 2,
        ((0, 535, 545, 2), (1, 535, 546, 3)),
        ((0, 600, 10, 65), (1, 600, 11, 65)),
        ((2, 46, 45, 4), (2, 46, 47, 4), (3, 64, 74, 5)),
    )
    _, edges, group, expr = generate(0, 1)
    assert exhaustive(tables, edges, group, expr) == travel(tables) == {540: (4, 0)}
    for observation, total in zip(tables[3][:2], (-4, 4)):
        one = tables[:3] + ((observation,),)
        assert exhaustive(one, edges, group, expr) == travel(one) == {540: (2, total)}
    missed = (tables[0], tables[1][1:], tables[2], tables[3])
    assert exhaustive(missed, edges, group, expr) == travel(missed) == {}
    for invalid in (0, -1, 8193, True):
        try:
            generate(0, invalid)
        except ValueError:
            continue
        raise AssertionError("Invalid size accepted")
    print("Schedule checks passed")


if __name__ == "__main__":
    main()
