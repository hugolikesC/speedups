"""Validate the query and compare tiny runs with an hourly accounting model."""

import operator
import sys
from itertools import product
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def inspect(node):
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
    nx, dx, tx, sx = inspect(a)
    ny, dy, ty, sy = inspect(b)
    length = tx * ty if op == "*" else tx + ty
    return nx + ny + 1, max(dx, dy) + 1, length, sx | sy


def evaluate(node, rows):
    if type(node) is int:
        return node
    op, a, b = node
    if op == "col":
        return rows[a][b]
    x, y = evaluate(a, rows), evaluate(b, rows)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    return x * y


def enumerate_query(tables, edges, group, expr):
    assert prod(map(len, tables)) <= 5000
    tests = {"<=": operator.le, "==": operator.eq}
    groups = {}
    for rows in product(*tables):
        if all(tests[op](rows[p][a], rows[c][b]) for c, (p, a, op, b) in enumerate(edges, 1)):
            groups.setdefault(rows[0][group], []).append(evaluate(expr, rows))
    return tuple((k, len(xs), sum(xs)) for k, xs in sorted(groups.items()))


def hourly(tables):
    plans, forecasts, prices, fleets = tables
    conditions = {day: (supply, credit, fee) for supply, day, credit, fee in forecasts}
    groups = {}
    for day, base_price, peak_price, commission in prices:
        allowance, credit, fee = conditions[day]
        for units, capacity, running, startup in fleets:
            for low, high, _, ramp in plans:
                remaining = allowance
                dollars = -units * startup
                previous = low
                for hour in range(24):
                    output = low if hour < 18 else high
                    price = base_price if hour < 18 else peak_price
                    if output > capacity or output > remaining:
                        break
                    remaining -= output
                    dollars += output * (price - commission - running - fee)
                    dollars -= (output - previous) * ramp
                    previous = output
                else:
                    count, total = groups.get(high, (0, 0))
                    groups[high] = count + 1, total + dollars + remaining * credit
    return tuple((k, *groups[k]) for k in sorted(groups))


def check(seed, n):
    job = generate(seed, n)
    assert type(job) is tuple and len(job) == 4 and job == generate(seed, n)
    tables, edges, group, expr = job
    assert type(tables) is tuple and len(tables) == 4
    assert tuple(map(len, tables)) == (n, (n + 2) // 3, n, (n + 3) // 4)
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    assert type(edges) is tuple and edges == ((0, 2, "<=", 0), (1, 1, "==", 0), (0, 1, "<=", 1))
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert type(p) is type(a) is type(b) is int and type(op) is str
        assert 0 <= p < child and 0 <= a < 4 and 0 <= b < 4
    assert type(group) is int and group == 1
    nodes, depth, terms, sources = inspect(expr)
    assert nodes <= 95 and depth <= 32 and terms == 10 and sources == set(range(4))
    plans, forecasts, prices, fleets = tables
    assert all(0 < low <= high and energy == 18 * low + 6 * high
               for low, high, energy, _ in plans)
    days = {row[1] for row in forecasts}
    assert len(days) == len(forecasts) and days == {row[0] for row in prices}
    assert all(units * 20 <= cap <= units * 25 for units, cap, _, _ in fleets)
    if n <= 13:
        assert enumerate_query(*job) == hourly(tables)
    return edges, group, expr


def main():
    for seed in (2, 10, 103):
        for n in (1, 4, 8, 13):
            check(seed, n)
    schema = check(11, 8192)

    # One plan exactly exhausts both limits. Each other plan fails just one.
    small = (
        ((20, 60, 720, 5), (25, 55, 780, 5), (10, 65, 570, 5)),
        ((720, 0, 60, 2), (600, 1, 62, 1)),
        ((0, -4, 35, 1), (0, -20, 0, 1), (1, 80, 94, 1)),
        ((3, 60, 3, 90),),
    )
    assert enumerate_query(small, *schema) == hourly(small) == ((60, 2, -5620),)
    print("All generator checks passed.")


if __name__ == "__main__":
    main()
