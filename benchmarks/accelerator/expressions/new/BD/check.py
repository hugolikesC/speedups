"""Compare small generated queries with a direct bookbinding calculation."""

import os
import sys
from itertools import product
from math import prod
from operator import add, eq, le, mul, sub

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


RELATIONS = {"==": eq, "<=": le}
OPERATIONS = {"+": add, "-": sub, "*": mul}


def inspect_expr(node, inputs, depth=1):
    assert depth <= 32
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1
    assert type(node) is tuple and len(node) == 3
    op, x, y = node
    assert type(op) is str
    if op == "col":
        assert type(x) is int and 0 <= x < 4
        assert type(y) is int and 0 <= y < 4
        inputs.add(x)
        return 1, 1
    assert op in OPERATIONS
    left, a = inspect_expr(x, inputs, depth + 1)
    right, b = inspect_expr(y, inputs, depth + 1)
    return left + right + 1, a * b if op == "*" else a + b


def validate(case, n):
    assert type(case) is tuple and len(case) == 4
    tables, edges, group, expr = case
    assert type(tables) is tuple and len(tables) == 4
    assert tuple(map(len, tables)) == (n, (n + 3) // 4, (n + 31) // 32, (n + 1) // 2)
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= 16384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    runs, editions, lines, openings = tables
    assert {row[3] for row in runs} == set(range(1, n + 1))
    assert {row[1] for row in editions} == set(range(len(editions)))
    assert {row[2] for row in lines} == set(range(len(lines)))
    assert {row[1] for row in openings} == set(range(len(lines)))
    assert all(0 <= title < len(editions) and qty > extra > 0
               for title, qty, extra, _ in runs)
    assert all(prep > 0 and extra >= 0 and thickness > 0
               for prep, _, extra, thickness in editions)
    assert all(limit > 0 and speed > 0 and setup > 0 for limit, speed, _, setup in lines)
    assert all(minutes > stop + clean >= 0 for stop, _, minutes, clean in openings)
    assert type(group) is int and group == 3
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        parent, a, op, b = edge
        assert type(parent) is int and 0 <= parent < child
        assert type(a) is int and 0 <= a < 4 and type(b) is int and 0 <= b < 4
        assert type(op) is str and op in RELATIONS
    assert {edge[2] for edge in edges} == set(RELATIONS)
    inputs = set()
    nodes, terms = inspect_expr(expr, inputs)
    assert nodes <= 95 and terms == 9 and inputs == set(range(4))


def evaluate(node, rows):
    if type(node) is int:
        return node
    op, x, y = node
    if op == "col":
        return rows[x][y]
    return OPERATIONS[op](evaluate(x, rows), evaluate(y, rows))


def enumerate_query(tables, edges, group, expr):
    assert prod(map(len, tables)) <= 25_000
    results = {}
    for rows in product(*tables):
        if all(RELATIONS[op](rows[p][a], rows[i][b])
               for i, (p, a, op, b) in enumerate(edges, 1)):
            results.setdefault(rows[0][group], []).append(evaluate(expr, rows))
    return tuple((k, len(v), sum(v)) for k, v in sorted(results.items()))


def dispatch_sheet(tables):
    # Look up the edition and machine for each proposed pairing. Account
    # separately for each use of the block, without interpreting the query.
    runs, editions, lines, openings = tables
    books = {title: (spine, prep, delay) for prep, title, delay, spine in editions}
    binders = {line: (limit, ticks, setup) for limit, ticks, line, setup in lines}
    sheet = []
    for title, copies, waste, number in runs:
        spine, prep, delay = books[title]
        count = balance = 0
        for stop, line, minutes, clean in openings:
            limit, ticks, setup = binders[line]
            if limit < spine:
                continue
            count += 1
            balance += minutes * 600
            for lost in (prep, setup, stop, clean):
                balance -= lost * 600
            for units in (copies, waste):
                balance -= units * ticks
                balance -= units * delay
        if count:
            sheet.append((number, count, balance))
    return tuple(sorted(sheet))


def hand_check():
    # Two equal openings exactly fit the spine. Their positive slack
    # cancels one deficit on another line. The thickest book has no offer.
    tables = (
        ((4, 990, 10, 21), (5, 1000, 20, 8), (6, 500, 10, 1), (4, 490, 10, 20)),
        ((10, 4, 2, 30), (20, 5, 4, 31), (6, 6, 1, 61)),
        ((30, 16, 7, 5), (32, 22, 9, 10), (29, 8, 3, 2)),
        ((5, 7, 70, 10), (5, 7, 70, 10), (5, 9, 55, 10), (0, 3, 240, 5)),
    )
    expected = ((8, 1, -20520), (20, 3, 30000), (21, 3, 0))
    assert dispatch_sheet(tables) == expected
    assert enumerate_query(tables, *generate(7, 1)[1:]) == expected


if __name__ == "__main__":
    hand_check()
    for seed in (0, 1, -358, 73, 60019, 2**42 + 9):
        for n in (1, 2, 3, 4, 5, 11, 19, 31, 32, 33, 40, 8192):
            data = generate(seed, n)
            validate(data, n)
            assert data == generate(seed, n)
            if n <= 40:
                assert enumerate_query(*data) == dispatch_sheet(data[0]), (seed, n)
    print("Hand totals, 66 small comparisons and six maximum-size checks passed")
