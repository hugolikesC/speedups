"""Check the query against direct accounting of occupied warehouse hours."""

import operator
import os
import sys
from itertools import product
from math import prod

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


ARITHMETIC = {"+": operator.add, "-": operator.sub, "*": operator.mul}
RELATIONS = {">=": operator.ge, "==": operator.eq}


def inspect_expr(expr, depth, columns):
    assert depth <= 32
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, x, y = expr
    assert type(op) is str
    if op == "col":
        assert type(x) is type(y) is int and 0 <= x < 4 and 0 <= y < 4
        columns.add((x, y))
        return 1, 1
    assert op in ARITHMETIC
    left, a = inspect_expr(x, depth + 1, columns)
    right, b = inspect_expr(y, depth + 1, columns)
    return left + right + 1, a * b if op == "*" else a + b


def verify_shape(case, n):
    assert type(case) is tuple and len(case) == 4
    tables, edges, group, expr = case
    assert type(tables) is tuple and len(tables) == 4
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
    closes, postings, lines, cartons = tables
    assert len(closes) == (n + 7) // 8 and len(lines) == n
    assert len(cartons) == (n + 15) // 16
    assert all(0 <= sku < len(cartons) and paid > 0 and bonus == paid // 12
               for sku, paid, order, bonus in lines)
    assert all(sku == i and min(x, y, z) > 0
               for i, (sku, x, y, z) in enumerate(cartons))
    starts, ends = {}, {}
    for hour, lane, order, sign in postings:
        assert 0 <= hour <= closes[-1][2] and 0 <= lane < 12
        if sign == 1:
            assert order not in starts
            starts[order] = hour, lane
        else:
            assert sign == -1 and order in starts and order not in ends
            start, first_lane = starts[order]
            assert lane == first_lane and 9 <= hour - start <= 48
            ends[order] = hour
    assert set(starts) == {line[2] for line in lines} == set(range(max(1, n // 2)))
    assert type(group) is int and group == 2
    assert type(edges) is tuple and len(edges) == 3
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        parent, a, op, b = edge
        assert type(parent) is type(a) is type(b) is int
        assert 0 <= parent < child and 0 <= a < 4 and 0 <= b < 4
        assert type(op) is str and op in RELATIONS
    assert {edge[2] for edge in edges} == {">=", "=="}
    columns = set()
    nodes, terms = inspect_expr(expr, 1, columns)
    assert nodes <= 95 and terms == 4
    assert {i for i, j in columns} == {0, 1, 2, 3}


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, x, y = expr
    if op == "col":
        return rows[x][y]
    return ARITHMETIC[op](evaluate(x, rows), evaluate(y, rows))


def direct(tables, edges, group, expr):
    assert prod(map(len, tables)) <= 50_000
    answer = {}
    for rows in product(*tables):
        if all(RELATIONS[op](rows[p][a], rows[i][b])
               for i, (p, a, op, b) in enumerate(edges, 1)):
            key = rows[0][group]
            count, total = answer.get(key, (0, 0))
            answer[key] = count + 1, total + evaluate(expr, rows)
    return tuple((key, *answer[key]) for key in sorted(answer))


def occupied_hours(tables):
    # Bill the cartons present each hour, without evaluating the expression.
    closes, postings, lines, cartons = tables
    volumes = {sku: x * y * z for sku, x, y, z in cartons}
    arrivals = {o: h for h, _, o, sign in postings if sign == 1}
    departures = {o: h for h, _, o, sign in postings if sign == -1}
    answer = []
    for _, _, cutoff, _ in closes:
        count = total = 0
        for sku, paid, order, _ in lines:
            start = arrivals[order]
            end = departures.get(order, cutoff + 1)
            count += (start <= cutoff) + (end <= cutoff)
            for h in range(cutoff):
                if start <= h < end:
                    total += volumes[sku] * (paid + paid // 12)
        if count:
            answer.append((cutoff, count, total))
    return tuple(answer)


def boundaries():
    # Duplicate lots arrive exactly at a close and later leave together.
    tables = (
        ((1, 1, 8, 1), (1, 2, 16, 1), (1, 3, 24, 1), (2, 1, 32, 1)),
        ((8, 3, 0, 1), (13, 4, 1, 1), (24, 3, 0, -1)),
        ((1, 12, 0, 1), (1, 12, 0, 1), (0, 3, 1, 0)),
        ((0, 2, 3, 5), (1, 4, 5, 6)),
    )
    expected = ((8, 2, 0), (16, 3, 25230), (24, 5, 50910), (32, 5, 51630))
    plan = generate(0, 1)[1:]
    assert occupied_hours(tables) == expected
    assert direct(tables, *plan) == expected

    # Shift every posting forward one shift. There is no group at hour 8.
    closes, postings, lines, cartons = tables
    delayed = (closes + ((2, 2, 40, 1),),
               tuple((h + 8, lane, o, sign) for h, lane, o, sign in postings),
               lines, cartons)
    shifted = tuple((h + 8, count, volume) for h, count, volume in expected)
    assert occupied_hours(delayed) == shifted
    assert direct(delayed, *plan) == shifted


if __name__ == "__main__":
    boundaries()
    for seed in (0, 1, -17, 937, 123456789):
        for n in (1, 2, 3, 7, 8, 9, 16, 17, 25, 33, 8192):
            case = generate(seed, n)
            verify_shape(case, n)
            assert case == generate(seed, n)
            if n <= 33:
                assert direct(*case) == occupied_hours(case[0]), (seed, n)
    print("Boundary cases, 50 direct comparisons and five full-size inputs passed")
