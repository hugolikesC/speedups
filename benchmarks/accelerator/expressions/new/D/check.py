"""Verify the generated schema and independently price tiny dispatch options."""

import sys
from itertools import product
from math import prod
from operator import add, eq, ge, mul, sub
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate

ARITHMETIC = {"+": add, "-": sub, "*": mul}
CONDITIONS = {"==": eq, ">=": ge}


def inspect(expr):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1, set()
    assert type(expr) is tuple and len(expr) == 3
    op, x, y = expr
    assert type(op) is str
    if op == "col":
        assert type(x) is type(y) is int and 0 <= x < 4 and 0 <= y < 4
        return 1, 1, 1, {x}
    assert op in ARITHMETIC
    a, d, p, u = inspect(x)
    b, e, q, v = inspect(y)
    terms = p * q if op == "*" else p + q
    return a + b + 1, max(d, e) + 1, terms, u | v


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, x, y = expr
    if op == "col":
        return rows[x][y]
    return ARITHMETIC[op](evaluate(x, rows), evaluate(y, rows))


def compare(tables, edges, group, expr):
    assert prod(map(len, tables)) <= 4096
    groups = {}
    for rows in product(*tables):
        code, km, rate, fee = rows[0]
        service, limit, occupied, _ = rows[1]
        length, wagons, tare, capacity = rows[2]
        load, price, handling, fixed = rows[3]
        matched = all(CONDITIONS[op](rows[p][a], rows[c][b])
                      for c, (p, a, op, b) in enumerate(edges, 1))
        assert matched == (code == service and occupied + length <= limit and load <= capacity)
        if matched:
            cargo_cost = load * km * rate + load * handling
            equipment_cost = wagons * fee + tare * km * rate
            margin = load * price - fixed - cargo_cost - equipment_cost
            assert evaluate(expr, rows) == margin and rows[0][group] == code
            groups.setdefault(code, []).append(margin)
    return tuple((k, len(xs), sum(xs)) for k, xs in sorted(groups.items()))


def check(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 4
    assert result == generate(seed, n)
    tables, edges, group, expr = result
    assert type(tables) is tuple and len(tables) == 4
    assert tuple(map(len, tables)) == ((n + 31) // 32, n, n, n)
    for table in tables:
        assert type(table) is tuple
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    assert type(group) is int and group == 0
    assert type(edges) is tuple and edges == ((0, 0, "==", 0), (1, 3, ">=", 0), (2, 3, ">=", 0))
    for i, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert type(p) is type(a) is type(b) is int and type(op) is str
        assert 0 <= p < i and 0 <= a < 4 and 0 <= b < 4 and op in CONDITIONS
    nodes, depth, terms, sources = inspect(expr)
    assert nodes <= 95 and depth <= 32 and terms <= 16 and len(sources) >= 2
    for service, limit, occupied, spare in tables[1]:
        assert 0 <= service < len(tables[0]) and tables[0][service][0] == service
        assert 0 <= spare == limit - occupied
    for length, wagons, tare, capacity in tables[2]:
        assert wagons >= 1 and all(x > 0 and x % wagons == 0 for x in (length, tare, capacity))
    if n <= 12:
        compare(*result)
    return edges, group, expr


if __name__ == "__main__":
    for seed in range(10):
        for n in (1, 3, 7, 12):
            check(seed, n)
    schema = check(103, 8192)
    services = ((7, 250, 4, 2000), (11, 245, 3, 2500))
    exact = (7, 6200, 5900, 300)
    departures = (exact, (11, 6200, 5901, 299), exact)
    blocks = ((300, 2, 44, 120),)
    bids = ((120, 2200, 200, 5000), (120, 1500, 200, 5000), (121, 1850, 200, 5000))
    assert compare((services, departures, blocks, bids), *schema) == ((7, 4, 100000),)
    print("OK")
