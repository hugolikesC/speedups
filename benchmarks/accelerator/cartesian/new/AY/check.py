"""Check the expression against a face-by-face area calculation in mm²."""

import os
import sys
from itertools import product

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


def inspect_tree(expr, fields):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < 2
        assert type(b) is int and 0 <= b < 4
        fields.add((a, b))
        return 1, 1, 1
    assert op in ("+", "-", "*")
    sa, da, ta = inspect_tree(a, fields)
    sb, db, tb = inspect_tree(b, fields)
    return 1 + sa + sb, 1 + max(da, db), ta * tb if op == "*" else ta + tb


def evaluate(expr, pair):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return pair[a][b]
    left = evaluate(a, pair)
    right = evaluate(b, pair)
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    return left * right


def area_gap_mm2(hull, trial):
    length, beam, side, masked = hull
    fill, residue, spread, stripe = trial
    length *= 100
    beam *= 100
    required = 2 * (length * beam - masked * 10_000)
    for edge in (length, beam, length, beam):
        required += edge * (side * 200 + stripe * 100)
    square_mm_per_ml = spread * 10
    return fill * square_mm_per_ml - residue * square_mm_per_ml - required


def check(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 2
    assert result == generate(seed, n)
    tables, expr = result
    assert type(tables) is tuple and len(tables) == 2
    assert tuple(map(len, tables)) == (n, (n + 1) // 2)
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and 0 < x <= 1_000_000 for x in row)
    assert all(masked < length * beam for length, beam, _, masked in tables[0])
    assert all(residue < fill for fill, residue, _, _ in tables[1])
    assert max(t[3] for t in tables[1]) <= min(h[2] for h in tables[0])
    fields = set()
    nodes, depth, terms = inspect_tree(expr, fields)
    assert nodes <= 127 and depth <= 32 and 1 <= terms <= 64
    assert fields == set(product(range(2), range(4)))

    if n <= 25:
        total = direct = 0
        for pair in product(*tables):
            gap = area_gap_mm2(*pair)
            score = evaluate(expr, pair)
            assert type(score) is int and score * 100 == gap * gap
            total += score
            direct += gap * gap
        assert 100 * total == direct


if __name__ == "__main__":
    for seed in (1, 2, 3):
        for size in (1, 4, 13, 25):
            check(seed, size)
    assert generate(1, 13)[0] != generate(2, 13)[0]
    check(11, 8192)

    # An exact fit and one extra or missing millilitre.
    _, formula = generate(0, 1)
    hull = (56, 21, 5, 7)
    for change in (-1, 0, 1):
        trial = (5000 + change, 200, 840, 1)
        assert evaluate(formula, (hull, trial)) == (840 * change) ** 2
