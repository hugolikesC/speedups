"""Check the formula against a millimetre-by-millimetre print layout."""

import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def dimensions(node):
    if type(node) is int:
        assert -1_000_000 <= node <= 1_000_000
        return 1, 1, 1
    assert type(node) is tuple and len(node) == 3
    op, a, b = node
    assert type(op) is str
    if op == "col":
        assert type(a) is type(b) is int and 0 <= a < 4 and 0 <= b < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    na, da, ta = dimensions(a)
    nb, db, tb = dimensions(b)
    return 1 + na + nb, 1 + max(da, db), ta * tb if op == "*" else ta + tb


def evaluate(node, rows):
    if type(node) is int:
        return node
    op, a, b = node
    if op == "col":
        return rows[a][b]
    left, right = evaluate(a, rows), evaluate(b, rows)
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    return left * right


def direct(rows):
    (width, height, side, end), design, order, press = rows
    band, colour, black, reserve = design
    cartons, packs, extra, samples = order
    colour_rate, black_rate, startup, purge = press
    ink = 0
    for y in range(height):
        if y < end or y >= height - end - reserve:
            continue
        rate = colour * colour_rate if y < end + band else black * black_rate
        ink += len(range(side, width - side)) * rate
    production = cartons * (packs * ink)
    return production + extra * ink + samples * ink + startup * ink + purge * 1000 * 1000


def checked(seed, n):
    data = generate(seed, n)
    assert type(data) is tuple and len(data) == 2 and data == generate(seed, n)
    tables, expr = data
    assert type(tables) is tuple and len(tables) == 4
    assert tuple(map(len, tables)) == (n, max(1, n // 2), n, max(1, n // 8))
    for table in tables:
        assert type(table) is tuple
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and 0 <= v <= 1_000_000 for v in row)
    nodes, depth, terms = dimensions(expr)
    assert nodes <= 127 and depth <= 32 and terms == 41
    formats, artwork, orders, _ = tables
    assert min(w - 2 * side for w, _, side, _ in formats) > 0
    assert min(h - 2 * end for _, h, _, end in formats) > max(
        band + reserve for band, _, _, reserve in artwork)
    assert all(0 < spares < cartons * packs for cartons, packs, spares, _ in orders)
    if n <= 16:
        for rows in product(*tables):
            assert evaluate(expr, rows) == direct(rows)
    return expr


if __name__ == "__main__":
    for seed in (-23, 0, 1):
        for n in (1, 3, 10, 16):
            checked(seed, n)
    expr = checked(53, 8192)
    hand = ((60, 50, 5, 5), (10, 500, 100, 5), (2, 10, 1, 3), (4, 2, 6, 1))
    # Thirty labels at 1.25 microlitres each and one microlitre of purge.
    assert evaluate(expr, hand) == direct(hand) == 38_500_000
    print("Passed shape, unit, direct layout and large generation checks.")
