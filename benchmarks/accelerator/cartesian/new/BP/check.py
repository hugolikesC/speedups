"""Check expression constraints and count the individual pieces of waste."""

import os
import sys
from itertools import product

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


def shape(node, columns):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 1
    assert type(node) is tuple and len(node) == 3
    op, a, b = node
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < 4
        assert type(b) is int and 0 <= b < 4
        columns.add((a, b))
        return 1, 1, 1
    assert op in ("+", "-", "*")
    na, da, ta = shape(a, columns)
    nb, db, tb = shape(b, columns)
    return na + nb + 1, max(da, db) + 1, ta * tb if op == "*" else ta + tb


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


def scraps(stock, panel, order, cut):
    left, usable, right, gsm = stock
    width, body, hem, notch = panel
    rows, last, plies, lays = order
    lead, tail, gap, strip = cut
    roll = left + usable + right
    waste = lead * roll + tail * roll
    for i in range(rows):
        if i:
            waste += gap * (roll - strip)
        count = last if i == rows - 1 else 3
        leftover = usable - strip - count * width
        assert leftover >= (count - 1) * gap
        waste += (left + right + leftover) * (body + hem)
        waste += count * 2 * notch**2
    return waste * gsm * plies * lays


def check(seed, n):
    data = generate(seed, n)
    assert type(data) is tuple and len(data) == 2
    assert data == generate(seed, n)
    tables, expr = data
    assert type(tables) is tuple and len(tables) == 4
    for table in tables:
        assert type(table) is tuple and len(table) == n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and 0 <= x <= 1_000_000 for x in row)
    columns = set()
    nodes, depth, terms = shape(expr, columns)
    assert nodes <= 127 and depth <= 32 and terms <= 64
    assert len(columns) == 16

    stocks, panels, orders, cuts = tables
    # Bound the widest layout across all independent choices without joining.
    widest = 3 * max(p[0] for p in panels) + max(3 * c[2] + c[3] for c in cuts)
    assert widest <= min(s[1] for s in stocks)
    assert all(2 * d < w and d < h for w, h, _, d in panels)
    assert all(r >= 1 and 1 <= k <= 3 and p > 0 and p % 2 == 0 and m > 0
               for r, k, p, m in orders)
    if n <= 4:
        observed = expected = 0
        for rows in product(*tables):
            x = evaluate(expr, rows)
            y = scraps(*rows)
            assert type(x) is int and x == y > 0
            observed += x
            expected += y
        assert observed == expected


if __name__ == "__main__":
    for seed in (1, 2, 19):
        for size in (1, 3, 4):
            check(seed, size)
    check(47, 8192)
