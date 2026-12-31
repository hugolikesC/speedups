"""Validate generated bookings against a direct sector-by-sector calculation."""

import sys
from itertools import product
from math import prod
from operator import eq, le
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def shape(tree, width):
    if type(tree) is int:
        assert abs(tree) <= 1000000
        return 1, 1, 1
    assert type(tree) is tuple and len(tree) == 3
    op, a, b = tree
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < width
        assert type(b) is int and 0 <= b < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    x, dx, tx = shape(a, width)
    y, dy, ty = shape(b, width)
    return x + y + 1, max(dx, dy) + 1, tx * ty if op == "*" else tx + ty


def validate(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 4
    assert result == generate(seed, n)
    tables, edges, group, expr = result
    assert type(tables) is tuple and 3 <= len(tables) <= 6
    assert type(group) is int and 0 <= group < 4
    assert type(edges) is tuple and len(edges) == len(tables) - 1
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
        assert type(op) is str and op in ("==", "<=")
    assert {edge[2] for edge in edges} == {"==", "<="}
    nodes, depth, terms = shape(expr, len(tables))
    assert nodes <= 95 and depth <= 32 and terms <= 16

    exhibitors, displays, booths, sessions = tables
    assert len(displays) == n and len(exhibitors) == (n + 2) // 3
    assert len(booths) == (2 * n + 2) // 3
    assert {x[1] for x in exhibitors} == {x[0] for x in displays}
    assert {x[0] for x in sessions} == {x[0] for x in booths}
    assert all(0 < cap < w * d for _, w, d, cap in booths)
    longest = max(x[2] + x[3] for x in exhibitors) + max(x[1] * x[2] for x in displays)
    assert all(end - start - pause > longest for _, start, end, pause in sessions)
    return result


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    x, y = evaluate(a, rows), evaluate(b, rows)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    return x * y


def declared(tables, edges, group, expr):
    assert prod(map(len, tables)) <= 10000
    comparisons = {"==": eq, "<=": le}
    totals = {}
    for rows in product(*tables):
        if all(comparisons[op](rows[p][a], rows[i][b])
               for i, (p, a, op, b) in enumerate(edges, 1)):
            sector = rows[0][group]
            count, score = totals.get(sector, (0, 0))
            totals[sector] = count + 1, score + evaluate(expr, rows)
    return totals


def direct(tables):
    exhibitors, displays, booths, sessions = tables
    clients = {client: (sector, unpack + pack) for sector, client, unpack, pack in exhibitors}
    totals = {}
    for hall, width, depth, cap in booths:
        for room, start, end, pause in sessions:
            if room != hall:
                continue
            for client, units, minutes, area in displays:
                if area > cap:
                    continue
                sector, handling = clients[client]
                duration = end - start - pause - handling - units * minutes
                score = duration * width * depth - duration * area
                count, subtotal = totals.get(sector, (0, 0))
                totals[sector] = count + 1, subtotal + score
    return totals


def main():
    for seed in (0, 1, 17, 81):
        for n in (1, 2, 3, 6, 10, 14):
            args = validate(seed, n)
            assert declared(*args) == direct(args[0])
    validate(5, 37)
    _, edges, group, expr = validate(17, 8192)
    # Three booths across two halls. One cap is exact, one misses by one.
    boundary = (
        ((3, 11, 15, 5),),
        ((11, 2, 5, 6),),
        ((8, 3, 4, 6), (8, 3, 4, 5), (9, 4, 3, 7)),
        ((8, 480, 720, 10), (8, 480, 720, 10), (9, 500, 800, 0)),
    )
    assert declared(boundary, edges, group, expr) == direct(boundary) == {3: (3, 4020)}
    assert generate(1, 14) != generate(81, 14)
    for invalid in (0, 8193, True):
        try:
            generate(1, invalid)
        except ValueError:
            continue
        raise AssertionError("Unexpected input size accepted")
    print("OK")


if __name__ == "__main__":
    main()
