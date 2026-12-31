"""Check expression bounds and independently total the parts in small orders."""

import os
import sys
from itertools import product

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


def shape(expr, tables):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < len(tables)
        assert type(b) is int and 0 <= b < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    an, ad, at = shape(a, tables)
    bn, bd, bt = shape(b, tables)
    return 1 + an + bn, 1 + max(ad, bd), at * bt if op == "*" else at + bt


def value(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    left, right = value(a, rows), value(b, rows)
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    return left * right


def parts_mass(starter, expansion, masses, order):
    # Tally pieces by kind, adding each passing loop and siding separately.
    loops, length, sidings, depth = expansion
    cartons, bundles, attached, loose = order
    pieces = [cartons * bundles * qty for qty in starter]
    packs = loose + sum(bundles * attached for _ in range(cartons))
    for _ in range(loops):
        pieces[0] += length * packs
        pieces[2] += 2 * packs
    for _ in range(sidings):
        pieces[0] += depth * packs
        pieces[2] += packs
        pieces[3] += packs
    return sum(count * mass for count, mass in zip(pieces, masses))


def check(seed, n):
    args = generate(seed, n)
    assert type(args) is tuple and len(args) == 2
    assert args == generate(seed, n)
    tables, expr = args
    assert type(tables) is tuple and len(tables) == 4
    assert tuple(map(len, tables)) == ((n + 3) // 4, (n + 3) // 4, (n + 1) // 2, n)
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    for _, curves, points, stops in tables[0]:
        assert curves in (12, 24) and points == stops + 2 * (curves // 12 - 1)
    for _, bundles, attached, _ in tables[3]:
        assert bundles * (2 + attached) == 24
    nodes, depth, terms = shape(expr, tables)
    assert nodes <= 127 and depth <= 32 and 1 <= terms <= 64
    if n <= 13:
        actual = expected = 0
        for rows in product(*tables):
            result = value(expr, rows)
            direct = parts_mass(*rows)
            assert result == direct
            actual += result
            expected += direct
        assert actual == expected > 0


if __name__ == "__main__":
    for seed in (1, 2, 3):
        for n in (1, 4, 9, 13):
            check(seed, n)
    assert generate(1, 9)[0] != generate(2, 9)[0]
    check(7, 8192)
