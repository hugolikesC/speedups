"""Verify the generated query against the physical grid on small instances."""

import sys
from collections import defaultdict
from itertools import product
from operator import add, eq, ge, mul, sub
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def validate_tree(node, fields):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 1
    assert type(node) is tuple and len(node) == 3
    op, left, right = node
    assert type(op) is str
    if op == "col":
        assert type(left) is int and 0 <= left < 3
        assert type(right) is int and 0 <= right < 4
        fields.add(left)
        return 1, 1, 1
    assert op in ("+", "-", "*")
    a, b, c = validate_tree(left, fields)
    d, e, f = validate_tree(right, fields)
    return a + d + 1, max(b, e) + 1, c * f if op == "*" else c + f


def query(tables, edges, group, expr):
    comparisons = {"==": eq, ">=": ge}
    arithmetic = {"+": add, "-": sub, "*": mul}

    def value(node, rows):
        if type(node) is int:
            return node
        op, a, b = node
        if op == "col":
            return rows[a][b]
        return arithmetic[op](value(a, rows), value(b, rows))

    assert max(map(len, tables)) <= 16
    results = {}
    for rows in product(*tables):
        if all(comparisons[op](rows[p][a], rows[i][b])
               for i, (p, a, op, b) in enumerate(edges, 1)):
            key = rows[0][group]
            count, total = results.get(key, (0, 0))
            results[key] = count + 1, total + value(expr, rows)
    return results


def layout(tables):
    pallets, openings, cartons = tables
    positions = defaultdict(list)
    for _, column, pallet, _ in openings:
        positions[pallet].append((-40, 0, 40)[column])
    results = {}
    for station, pallet, spare, initial in pallets:
        for mass, _, bias, facing in cartons:
            if spare - mass < 0:
                continue
            extra = mass * bias
            for x in positions[pallet]:
                base = initial + x * mass
                adjusted = base - extra if facing == -1 else base + extra
                count, total = results.get(station, (0, 0))
                results[station] = count + 1, total + adjusted**2
    return results


def verify(seed, n):
    out = generate(seed, n)
    assert type(out) is tuple and len(out) == 4 and out == generate(seed, n)
    tables, edges, group, expr = out
    assert type(tables) is tuple and len(tables) == 3
    for table in tables:
        assert type(table) is tuple and n <= len(table) <= 2 * n <= 16384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    pallets, openings, options = tables
    assert len(pallets) == n and {r[1] for r in pallets} == set(range(n))
    positions = defaultdict(set)
    for row, col, key, x in openings:
        assert row in (0, 1) and 0 <= col <= 2 and x == (col - 1) * 40
        assert key in range(n) and (row, col) not in positions[key]
        positions[key].add((row, col))
    for station, key, spare, moment in pallets:
        filled = 6 - len(positions[key])
        assert 1 <= station <= 6 and filled in (4, 5)
        assert 10 * filled <= 120 - spare <= 24 * filled and moment % 40 == 0
    cartons = defaultdict(dict)
    for weight, key, bias, face in options:
        assert 8 <= weight <= 40 and abs(bias) <= 5
        assert face in (-1, 1) and face not in cartons[key]
        cartons[key][face] = (weight, bias)
    assert cartons.keys() == set(range(n))
    assert all(1 in turns and len(set(turns.values())) == 1 for turns in cartons.values())

    assert type(group) is int and group == 0
    assert type(edges) is tuple and len(edges) == 2
    for i, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert all(type(x) is int for x in (p, a, b)) and type(op) is str
        assert 0 <= p < i and 0 <= a <= 3 and 0 <= b <= 3
    assert edges == ((0, 1, "==", 2), (0, 2, ">=", 0))
    fields = set()
    nodes, depth, terms = validate_tree(expr, fields)
    assert nodes <= 95 and depth <= 32 and terms <= 16 and fields == {0, 1, 2}
    if n <= 8:
        assert query(*out) == layout(tables)
    return edges, group, expr


if __name__ == "__main__":
    for n in (1, 2, 3, 5, 8):
        for seed in (0, 1, -55, 211, 4173, 60098):
            verify(seed, n)
    plan = verify(402, 8192)
    # Two legal orientations are separate choices even for a centered load.
    exact = (((2, 71, 15, -600), (1, 72, 15, 0), (3, 73, 14, 0)),
             ((1, 2, 71, 40), (0, 0, 72, -40), (1, 1, 73, 0)),
             ((15, 5, 0, 1), (15, 5, 0, -1), (16, 6, 0, 1)))
    assert query(exact, *plan) == layout(exact) == {2: (2, 0), 1: (2, 720000)}
    print("Checks passed")
