"""Compare the expression with a shift-by-shift accounting of occupied time."""

import os
import sys
from itertools import product
from operator import add, mul, sub

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


def shape(expr, sources):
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
    assert op in ("+", "-", "*")
    na, da, ta = shape(a, sources)
    nb, db, tb = shape(b, sources)
    return na + nb + 1, max(da, db) + 1, ta * tb if op == "*" else ta + tb


def value(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    return {"+": add, "-": sub, "*": mul}[op](value(a, rows), value(b, rows))


def day(mix, cell, plan):
    shifts, seconds, trays, starts = plan
    joules = (86400 - shifts * seconds) * 60
    for shift in range(shifts):
        idle = seconds
        if shift < starts:
            idle -= 120
            joules += 120 * 3000
        for _ in range(trays):
            for count, cycle in zip(mix[:3], cell[:3]):
                if count:
                    idle -= 20
                    joules += 20 * 1300
                    idle -= count * cycle
                    joules += count * cycle * (500 + cell[3])
        assert idle >= 0
        joules += idle * 500
    return joules


def check(seed, n):
    case = generate(seed, n)
    assert type(case) is tuple and len(case) == 2
    assert case == generate(seed, n)
    tables, expr = case
    assert type(tables) is tuple and len(tables) == 3
    for table in tables:
        assert type(table) is tuple and len(table) == n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
    sources = set()
    nodes, depth, terms = shape(expr, sources)
    assert nodes <= 127 and depth <= 32 and terms <= 64
    assert sources == {0, 1, 2}

    mixes, cells, plans = tables
    for mix in mixes:
        assert min(mix[:3]) >= 0 and 10 <= sum(mix[:3]) <= 18
        assert mix[3] == sum(v > 0 for v in mix[:3])
    for small, medium, large, motor in cells:
        assert 0 < small < medium < large <= 50 and motor > 0
    for shifts, seconds, trays, starts in plans:
        assert 1 <= starts <= shifts and shifts * seconds <= 86400
        assert trays > 0 and 120 + trays * (18 * 50 + 3 * 20) <= seconds

    if n <= 5:
        actual = expected = 0
        for rows in product(*tables):
            result = value(expr, rows)
            direct = day(*rows)
            assert result == direct
            actual += result
            expected += direct
        assert actual == expected


if __name__ == "__main__":
    for seed in (1, 2, 41):
        for n in (1, 3, 5):
            check(seed, n)
    check(17, 8192)
    print("Expression, schedule capacity and energy checks passed.")
