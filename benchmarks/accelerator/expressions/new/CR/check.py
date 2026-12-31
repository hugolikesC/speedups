"""Check the generated queries against individual kiln bills."""

import sys
from itertools import product
from operator import add, eq, ge, mul, sub
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


ARITHMETIC = {"+": add, "-": sub, "*": mul}
COMPARE = {">=": ge, "==": eq}


def inspect_expr(expr, sources):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < 3
        assert type(b) is int and 0 <= b < 4
        sources.add(a)
        return 1, 1, 1
    assert op in ARITHMETIC
    na, da, ta = inspect_expr(a, sources)
    nb, db, tb = inspect_expr(b, sources)
    return na + nb + 1, max(da, db) + 1, ta * tb if op == "*" else ta + tb


def validate(query, n):
    assert type(query) is tuple and len(query) == 4
    tables, edges, group, expr = query
    assert type(tables) is tuple and len(tables) == 3
    assert type(group) is int and group == 0
    sizes = ((n + 31) // 32, n, (n + 23) // 24)
    for table, size in zip(tables, sizes):
        assert type(table) is tuple and len(table) == size
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    offers, runs, cards = tables
    assert len({r[0] for r in offers}) == len(offers)
    assert len({r[0] for r in cards}) == len(cards)
    assert {r[0] for r in runs} == {r[0] for r in cards}
    assert all(minutes > 0 and min(peak, off) >= 0 and peak + off > 0
               for _, minutes, peak, off in runs)
    assert all(peak > off > 0 and fee >= 0 for _, peak, off, fee in cards)
    assert all(cap > 0 and rate > 0 and fee >= 0 for _, cap, rate, fee in offers)
    assert type(edges) is tuple and len(edges) == 2
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert type(p) is int and 0 <= p < child
        assert type(a) is type(b) is int and 0 <= a < 4 and 0 <= b < 4
        assert type(op) is str and op in COMPARE
    assert {edge[2] for edge in edges} == set(COMPARE)
    sources = set()
    nodes, depth, terms = inspect_expr(expr, sources)
    assert nodes <= 95 and depth <= 32 and terms <= 16
    assert sources == {0, 1, 2}


def value(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    return ARITHMETIC[op](value(a, rows), value(b, rows))


def tiny_query(tables, edges, group, expr):
    assert max(map(len, tables)) <= 65
    totals = {}
    for rows in product(*tables):
        if all(COMPARE[op](rows[p][a], rows[i][b])
               for i, (p, a, op, b) in enumerate(edges, 1)):
            key = rows[0][group]
            count, total = totals.get(key, (0, 0))
            totals[key] = count + 1, total + value(expr, rows)
    return tuple((key, *totals[key]) for key in sorted(totals))


def bills(offers, runs, cards):
    prices = {card: (high, low, fee) for card, high, low, fee in cards}
    answers = []
    for number, cap, rate, fee in offers:
        savings = []
        for card, minutes, peak, off_peak in runs:
            if minutes > cap:
                continue
            high, low, base = prices[card]
            original = base * 1000 + high * peak + low * off_peak
            alternative = fee * 1000 + rate * (peak + off_peak)
            savings.append(original - alternative)
        if savings:
            answers.append((number, len(savings), sum(savings)))
    return tuple(sorted(answers))


def main():
    for seed in (0, -17, 90823):
        for n in (1, 8, 24, 25, 32, 33, 65, 8192):
            query = generate(seed, n)
            assert query == generate(seed, n)
            validate(query, n)
            if n <= 65:
                assert tiny_query(*query) == bills(*query[0])

    # Include an exact fit, a cancellation, an unused card and a short offer.
    offers = ((33, 361, 20, 101), (32, 359, 5, 0), (31, 360, 20, 100))
    runs = ((8, 360, 1000, 0), (8, 360, 0, 1000), (8, 361, 1000, 0))
    cards = ((8, 30, 10, 100), (9, 24, 8, 90))
    tables = offers, runs, cards
    _, edges, group, expr = generate(0, 1)
    assert tiny_query(tables, edges, group, expr) == bills(*tables) == (
        (31, 2, 0), (33, 3, 7000)
    )
    assert tiny_query((offers[1:2], runs, cards), edges, group, expr) == ()
    twice = (offers, runs + runs, cards)
    assert tiny_query(twice, edges, group, expr) == ((31, 4, 0), (33, 6, 14000))


if __name__ == "__main__":
    main()
