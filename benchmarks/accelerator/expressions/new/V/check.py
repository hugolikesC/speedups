"""Check the rate-card export against independently priced print runs."""

from bisect import bisect_left
from itertools import accumulate, product
from math import prod
import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def shape(expr):
    if type(expr) is int:
        assert abs(expr) <= 1000000
        return 1, 1, 1, set()
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < 3
        assert type(b) is int and 0 <= b < 4
        return 1, 1, 1, {a}
    assert op in ("+", "-", "*")
    na, da, ta, sa = shape(a)
    nb, db, tb, sb = shape(b)
    terms = ta * tb if op == "*" else ta + tb
    return 1 + na + nb, 1 + max(da, db), terms, sa | sb


def validate(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 4
    assert result == generate(seed, n)
    tables, edges, group, expr = result
    assert type(tables) is tuple and len(tables) == 3
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= 16384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1000000 for x in row)
    cards, versions, runs = tables
    count = (n + 63) // 64
    assert 4 * count <= len(cards) <= 5 * count
    assert sum(base for _, _, _, base in cards) == count
    assert all(base == int(limit == 0) for _, limit, _, base in cards)
    assert len(versions) == 2 * n and n <= len(runs) <= 2 * n
    assert {row[0] for row in runs} == set(range(n))
    for job in range(n):
        old, new = versions[2 * job:2 * job + 2]
        assert old[0] == new[0] == job and old[1] > new[1] > 0
        assert (old[3], new[3]) == (1, -1)
    assert type(group) is int and group == 0
    assert type(edges) is tuple and edges == ((0, 1, "<", 1), (1, 0, "==", 0))
    for edge in edges:
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert all(type(x) is int for x in (p, a, b)) and type(op) is str
    nodes, depth, terms, sources = shape(expr)
    assert nodes <= 95 and depth <= 32 and terms == 5 and sources == {0, 1, 2}
    return result


def interpret(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    x, y = interpret(a, rows), interpret(b, rows)
    return x + y if op == "+" else x - y if op == "-" else x * y


def exhaustive(tables, edges, group, expr):
    assert prod(map(len, tables)) <= 4096
    matches = {}
    test = {"<": operator.lt, "==": operator.eq}
    for rows in product(*tables):
        if all(test[op](rows[p][a], rows[i][b])
               for i, (p, a, op, b) in enumerate(edges, 1)):
            matches.setdefault(rows[0][group], []).append(interpret(expr, rows))
    return {k: (len(v), sum(v)) for k, v in matches.items()}


def direct(tables):
    cards, versions, runs = tables
    stock = {(job, sign): (weight, paper) for job, weight, paper, sign in versions}
    schedules = {}
    for card, limit, step, _ in cards:
        schedules.setdefault(card, []).append((limit, step))
    result = {}
    for card, steps in schedules.items():
        limits, increments = zip(*sorted(steps))
        rates = tuple(accumulate(increments))
        count = 0
        costs = []
        for sign in (1, -1):
            bill = 0
            for job, paid, free, waste in runs:
                weight, paper = stock[job, sign]
                band = bisect_left(limits, weight)
                count += band
                bill += (paid + free) * (rates[band - 1] + paper) + waste * paper
            costs.append(bill)
        result[card] = count, costs[0] - costs[1]
    return result


def main():
    for seed in (3, 53, 214, 6102):
        for n in (1, 4, 8):
            batch = validate(seed, n)
            assert exhaustive(*batch) == direct(batch[0])
    _, edges, group, expr = validate(309, 8192)
    # Reaching 20 grams exactly drops the 20-gram surcharge. The second
    # rate card has no such change and the extra paper cost remains.
    tiny = (
        ((0, 0, 700, 1), (0, 20000, 300, 0), (1, 0, 600, 1), (1, 25000, 200, 0)),
        ((0, 21250, 24, 1), (0, 20000, 32, -1), (1, 17500, 14, 1), (1, 15000, 14, -1)),
        ((0, 90, 10, 5), (1, 250, 0, 8)),
    )
    assert exhaustive(tiny, edges, group, expr) == direct(tiny) == {
        0: (5, 29160), 1: (4, -840)
    }
    print("All checks passed")


if __name__ == "__main__":
    main()
