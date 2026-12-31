"""Validate the expression against individual floor cells and exposed edges."""

import os
import sys
from itertools import product

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


def inspect(expr):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < 3
        assert type(b) is int and 0 <= b < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    na, da, ta = inspect(a)
    nb, db, tb = inspect(b)
    terms = ta * tb if op == "*" else ta + tb
    return na + nb + 1, 1 + max(da, db), terms


def value(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    x, y = value(a, rows), value(b, rows)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def direct(room, layout, materials):
    length, width, cx, cy = room
    band, single, double, glazing = layout
    plain, border, skirting, threshold = materials
    x0, y0 = (length - cx) // 2, (width - cy) // 2
    floor = set(product(range(length), range(width)))
    floor.difference_update(product(range(x0, x0 + cx), range(y0, y0 + cy)))

    mass = walls = 0
    for x, y in floor:
        edge = min(x, y, length - x - 1, width - y - 1)
        mass += border if edge < band else plain
        for neighbor in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if neighbor not in floor:
                walls += 1
    doors = 2 * single + 4 * double
    mass += skirting * (walls - glazing - doors) + threshold * doors
    return mass


def check(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 2
    assert result == generate(seed, n)
    tables, expr = result
    assert type(tables) is tuple and len(tables) == 3
    assert tuple(map(len, tables)) == (n, (n + 3) // 4, (n + 7) // 8)
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= 65536
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -1_000_000 <= v <= 1_000_000 for v in row)
    nodes, depth, terms = inspect(expr)
    assert nodes <= 127 and depth <= 32 and 1 <= terms <= 64

    rooms, layouts, materials = tables
    widest = max(row[0] for row in layouts)
    shortest = min(min(row[:2]) for row in rooms)
    for length, width, cx, cy in rooms:
        assert (cx == 0) == (cy == 0)
        assert (length - cx) % 2 == (width - cy) % 2 == 0
        assert min(length - cx, width - cy) > 2 * widest
    for band, singles, doubles, glazing in layouts:
        assert band > 0 and 0 < 2 * singles + 4 * doubles <= shortest
        assert 0 <= glazing <= shortest
    assert all(0 < plain <= edge and min(trim, sill) > 0 for plain, edge, trim, sill in materials)
    if n <= 12:
        actual = expected = 0
        for rows in product(*tables):
            computed, counted = value(expr, rows), direct(*rows)
            assert type(computed) is int and computed == counted
            actual += computed
            expected += counted
        assert actual == expected


def main():
    _, expr = generate(0, 1)
    room = (12, 12, 2, 2)
    layout = (1, 1, 0, 4)
    materials = (1000, 1100, 100, 250)
    rows = (room, layout, materials)
    assert value(expr, rows) == direct(*rows) == 149_900
    for band in (1, 2):
        rows = (room, (band, 1, 0, 4), (1000, 1000, 100, 250))
        assert value(expr, rows) == direct(*rows) == 145_500
    for seed in (0, 1, 49, 904):
        for size in (1, 4, 7, 9, 12, 8192):
            check(seed, size)
    assert generate(0, 12)[0] != generate(1, 12)[0]


if __name__ == "__main__":
    main()
