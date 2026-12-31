"""Check input bounds and compare with a geometric breakdown of the scrap."""

import sys
from itertools import product
from math import isqrt, prod
from operator import add, eq, le, mul, sub
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate

MATH = {"+": add, "-": sub, "*": mul}
TEST = {"==": eq, "<=": le}


def inspect(expr):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1, set()
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is type(b) is int and 0 <= a < 3 and 0 <= b < 4
        return 1, 1, 1, {a}
    assert op in MATH
    x, d, p, u = inspect(a)
    y, e, q, v = inspect(b)
    terms = p * q if op == "*" else p + q
    return 1 + x + y, 1 + max(d, e), terms, u | v


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    return MATH[op](evaluate(a, rows), evaluate(b, rows))


def dimensions(layout):
    _, width, feed, area = layout
    side = isqrt(area // 6)
    across, down = (width + 1) // (side + 1), (feed + 1) // (side + 1)
    assert 6 * side**2 == area and (across, down) in ((2, 3), (3, 2))
    assert width == across * (side + 1) - 1 and feed == down * (side + 1) - 1
    return side, across, down


def compare(tables, edges, group, expr):
    assert prod(map(len, tables)) <= 4096
    groups = {}
    for layout, roll, order in product(*tables):
        rows = layout, roll, order
        matches = all(TEST[op](rows[p][a], rows[i][b])
                      for i, (p, a, op, b) in enumerate(edges, 1))
        style, width, feed, _ = layout
        usable, left, right, density = roll
        requested, qty, spares, leader = order
        assert matches == (style == requested and width <= usable)
        if not matches:
            continue

        # Partition each offcut into nonoverlapping strips, then add the leader.
        side, across, down = dimensions(layout)
        gaps = (across - 1) * feed + (down - 1) * across * side
        strips = (left + right + usable - width) * feed
        setup = (left + usable + right) * leader
        mass = density * (setup + (gaps + strips) * (qty + spares))
        assert evaluate(expr, rows) == mass
        assert layout[group] == style
        groups.setdefault(style, []).append(mass)
    return tuple((key, len(items), sum(items)) for key, items in sorted(groups.items()))


def check(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 4
    assert generate(seed, n) == result
    tables, edges, group, expr = result
    assert type(tables) is tuple and len(tables) == 3
    assert type(group) is int and group == 0
    for table in tables:
        assert type(table) is tuple and len(table) == n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    assert type(edges) is tuple and edges == ((0, 1, "<=", 0), (0, 0, "==", 0))
    for i, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert type(p) is type(a) is type(b) is int and type(op) is str
        assert 0 <= p < i and 0 <= a < 4 and 0 <= b < 4 and op in TEST
    nodes, depth, terms, sources = inspect(expr)
    assert nodes <= 95 and depth <= 32 and terms <= 16 and sources == {0, 1, 2}
    for layout in tables[0]:
        dimensions(layout)
    longest = max(row[2] for row in tables[0])
    assert all(longest * (qty + extra) + setup <= 5000 for _, qty, extra, setup in tables[2])
    if n <= 11:
        compare(*result)
    return edges, group, expr


if __name__ == "__main__":
    for seed in range(8):
        for size in (1, 2, 5, 11):
            check(seed, size)
    schema = check(53, 8192)
    exact = (122, 1, 2, 180)
    job = (7, 2, 0, 10)
    fixture = (((7, 122, 81, 9600),),
               (exact, (121, 1, 2, 180), exact),
               (job, (8, 2, 0, 10), job))
    assert compare(fixture, *schema) == ((7, 4, 1_656_000),)
    print("Passed 32 small batches, maximum-size generation and the exact-fit fixture")
