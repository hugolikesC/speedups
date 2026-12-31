"""Compare literal query enumeration with individual box office quotes."""

import os
import sys
from itertools import product
from math import prod
from operator import add, eq, ge, mul, sub

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


OPERATORS = {"+": add, "-": sub, "*": mul}
CONDITIONS = {"==": eq, ">=": ge}


def shape(tree):
    if type(tree) is int:
        assert abs(tree) <= 1_000_000
        return 1, 1, 1, set(), set()
    assert type(tree) is tuple and len(tree) == 3
    op, left, right = tree
    assert type(op) is str
    if op == "col":
        assert type(left) is type(right) is int and 0 <= left < 4 and 0 <= right < 4
        return 1, 1, 1, {left}, set()
    assert op in OPERATORS
    a, h, s, sources, ops = shape(left)
    b, k, t, others, more = shape(right)
    terms = s * t if op == "*" else s + t
    return 1 + a + b, 1 + max(h, k), terms, sources | others, ops | more | {op}


def validate(case, n):
    assert type(case) is tuple and len(case) == 4
    tables, edges, group, expr = case
    assert type(tables) is tuple and len(tables) == 4
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= 16384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    assert type(group) is int and group == 0
    assert type(edges) is tuple and len(edges) == 3
    for i, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        parent, a, op, b = edge
        assert type(parent) is type(a) is type(b) is int
        assert 0 <= parent < i and 0 <= a < 4 and 0 <= b < 4
        assert type(op) is str and op in CONDITIONS
    assert edges == ((0, 1, "==", 3), (0, 3, ">=", 2), (2, 1, "==", 0))
    nodes, depth, terms, sources, ops = shape(expr)
    assert nodes <= 95 and depth <= 32 and terms == 7
    assert sources == set(range(4)) and ops == set(OPERATORS)

    blocks, rates, parties, receipts = tables
    assert len(rates) == 4 * ((n + 127) // 128)
    assert 2 * len(rates) <= len(blocks) <= 6 * len(rates)
    assert len(parties) == len(receipts) == n
    tariffs = {code: (adult, reduced, show) for adult, reduced, show, code in rates}
    assert len(tariffs) == len(rates)
    assert {b[1] for b in blocks} == set(tariffs)
    for category, code, rebate, capacity in blocks:
        adult, reduced, show = tariffs[code]
        assert 1 <= category <= 4 and code == 10 * show + category
        assert capacity > 0 and 0 <= rebate < reduced < adult
    assert all(a >= 0 and c >= 0 and a + c == size > 0 for a, _, size, c in parties)
    assert all(0 <= fee < gift + card and min(gift, card) >= 0
               for _, fee, gift, card in receipts)
    refs = {r[0] for r in receipts}
    assert len(refs) == n and refs == {p[1] for p in parties}


def compute(tree, taken):
    if type(tree) is int:
        return tree
    op, left, right = tree
    if op == "col":
        return taken[left][right]
    return OPERATORS[op](compute(left, taken), compute(right, taken))


def enumerate_query(tables, edges, group, expr):
    assert prod(map(len, tables)) <= 4096
    totals = {}
    for taken in product(*tables):
        if all(CONDITIONS[op](taken[p][a], taken[i][b])
               for i, (p, a, op, b) in enumerate(edges, 1)):
            category = taken[0][group]
            count, cents = totals.get(category, (0, 0))
            totals[category] = count + 1, cents + compute(expr, taken)
    return tuple((k, *totals[k]) for k in sorted(totals))


def quotes(tables):
    blocks, rates, parties, receipts = tables
    bills = {ref: (fee, gift, card) for ref, fee, gift, card in receipts}
    prices = {code: (adult, reduced) for adult, reduced, _, code in rates}
    offers = {}
    for regular, ref, _, discounted in parties:
        fee, gift, card = bills[ref]
        for category, code, rebate, seats in blocks:
            if regular + discounted > seats:
                continue
            standard, reduced = prices[code]
            due = fee - gift - card
            for ticket in range(regular + discounted):
                due += standard if ticket < regular else reduced
                due -= rebate
            offers.setdefault(category, []).append(due)
    return tuple((k, len(v), sum(v)) for k, v in sorted(offers.items()))


def examples():
    _, edges, group, expr = generate(0, 1)
    blocks = ((1, 11, 0, 2), (2, 12, 100, 1), (1, 11, 0, 2))
    rates = ((1000, 500, 1, 11), (900, 600, 1, 12))
    parties = ((1, 41, 2, 1), (1, 42, 1, 0), (2, 43, 3, 1))
    receipts = ((43, 0, 0, 2100), (42, 100, 0, 1000), (41, 100, 200, 1500))
    # A charge and a refund cancel in each of the two identical blocks.
    tables = (blocks, rates, parties, receipts)
    assert quotes(tables) == enumerate_query(tables, edges, group, expr) == (
        (1, 4, 0), (2, 1, -100))
    # Only the exact fit survives when the single ticket is removed.
    tables = (blocks, rates, parties[::2], receipts[::2])
    assert quotes(tables) == enumerate_query(tables, edges, group, expr) == ((1, 2, -200),)
    tables = (blocks, rates, parties[-1:], receipts[:1])
    assert quotes(tables) == enumerate_query(tables, edges, group, expr) == ()


if __name__ == "__main__":
    examples()
    for seed in (-3, 0, 1, 9, 29, 721, 9415):
        for n in range(1, 7):
            case = generate(seed, n)
            validate(case, n)
            assert case == generate(seed, n)
            assert enumerate_query(*case) == quotes(case[0]), (seed, n)
    for n in (128, 129, 8192):
        case = generate(58, n)
        validate(case, n)
        assert case == generate(58, n)
    assert len(set(case[0][0])) < len(case[0][0])
    print("All checks passed.")
