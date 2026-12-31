"""Check the expression and compare tiny scenarios with shift-level arithmetic."""

from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def shape(expr, table_count):
    if type(expr) is int:
        assert -1_000_000 <= expr <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, left, right = expr
    assert type(op) is str
    if op == "col":
        assert type(left) is int and 0 <= left < table_count
        assert type(right) is int and 0 <= right < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    size_a, depth_a, terms_a = shape(left, table_count)
    size_b, depth_b, terms_b = shape(right, table_count)
    terms = terms_a * terms_b if op == "*" else terms_a + terms_b
    return 1 + size_a + size_b, 1 + max(depth_a, depth_b), terms


def value(expr, rows):
    if type(expr) is int:
        return expr
    op, left, right = expr
    if op == "col":
        return rows[left][right]
    a, b = value(left, rows), value(right, rows)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    return a * b


def direct(rows):
    # Account for the entire shift. Charge every unit at the incremental
    # rate, then add the scan overhead once per stop.
    tours, aisles, stops, units = rows[0]
    approach, bays, pitch, connector = rows[1]
    pace, first, extra, handoff = rows[2]
    crew, shift, breaks, setup = rows[3]
    traversals = tours * aisles
    distance = traversals * bays * pitch + (traversals - tours) * connector
    travel = (distance + 2 * tours * approach) * pace
    handling = tours * units * extra + tours * stops * (first - extra)
    paid = 600 * crew * shift
    blocked = 600 * crew * (breaks + setup)
    return paid - blocked - travel - handling - tours * handoff


def validate(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 2 and result == generate(seed, n)
    tables, expr = result
    assert type(tables) is tuple and len(tables) == 4
    for table, divisor in zip(tables, (1, 8, 2, 4)):
        assert type(table) is tuple and len(table) == (n + divisor - 1) // divisor
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -1_000_000 <= x <= 1_000_000 for x in row)
    assert all(g > 0 and 1 <= a <= s <= u for g, a, s, u in tables[0])
    assert all(0 < b * p <= 60 for _, b, p, _ in tables[1])
    assert all(first > extra > 0 for _, first, extra, _ in tables[2])
    assert all(shift > breaks + setup for _, shift, breaks, setup in tables[3])
    nodes, depth, terms = shape(expr, len(tables))
    assert nodes <= 127 and depth <= 32 and terms <= 64
    if n <= 12:
        actual = expected = 0
        for rows in product(*tables):
            computed, manual = value(expr, rows), direct(rows)
            assert computed == manual
            actual += computed
            expected += manual
        assert actual == expected
    return expr


def check():
    for seed in (0, 13, 421):
        for n in (1, 4, 9, 12):
            validate(seed, n)
    expr = validate(19, 8192)
    spare = ((80, 2, 6, 10), (10, 15, 2, 4), (10, 70, 20, 400), (3, 360, 30, 15))
    short = ((200, 5, 18, 36), (15, 20, 3, 6), (10, 80, 20, 400), (2, 360, 30, 15))
    assert value(expr, spare) == 427_800
    assert value(expr, short) == -770_000


if __name__ == "__main__":
    check()
