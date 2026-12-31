"""Check input limits and reconcile tiny quotes with an itemized bill."""

import sys
from itertools import product
from math import prod
from operator import eq, le
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def inspect_expression(expr, tables, used):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < len(tables)
        assert type(b) is int and 0 <= b < 4
        used.add(a)
        return 1, 1, 1
    assert op in ("+", "-", "*")
    sa, da, ta = inspect_expression(a, tables, used)
    sb, db, tb = inspect_expression(b, tables, used)
    return 1 + sa + sb, 1 + max(da, db), ta * tb if op == "*" else ta + tb


def validate(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 4 and result == generate(seed, n)
    tables, edges, group, expr = result
    assert type(tables) is tuple and len(tables) == 4
    assert type(group) is int and group == 0
    for table, divisor in zip(tables, (1, 2, 8, 32)):
        assert type(table) is tuple and len(table) == (n + divisor - 1) // divisor
        assert 1 <= len(table) <= 16384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert all(type(i) is int for i in (p, a, b)) and type(op) is str
        assert 0 <= p < child and 0 <= a < 4 and 0 <= b < 4
        assert op in ("<=", "==")
    assert {e[2] for e in edges} == {"<=", "=="}
    assert {pitch[1] for pitch in tables[1]} == {date[0] for date in tables[2]}
    used = set()
    size, depth, terms = inspect_expression(expr, tables, used)
    assert size <= 95 and depth <= 32 and terms <= 16 and used == set(range(4))
    return result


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


def bill(seller, pitch, fair, shuttle):
    craft, needed, crates, gross = seller
    width, site, rent, setup = pitch
    location, days, adjustment, entry = fair
    capacity, trip, handling, storage = shuttle
    if width < needed or location != site or capacity < crates:
        return None
    balance = -setup - entry - trip
    for day in range(days):
        balance += gross - rent - adjustment
        if day:
            balance -= crates * storage
    for _ in range(crates):
        balance -= handling
    return craft, balance


def reconcile(tables, edges, group, expr):
    assert prod(map(len, tables)) <= 11_000
    tests = {"==": eq, "<=": le}
    totals = {}
    for rows in product(*tables):
        expected = bill(*rows)
        selected = all(tests[op](rows[p][a], rows[c][b])
                       for c, (p, a, op, b) in enumerate(edges, 1))
        assert selected == (expected is not None)
        if selected:
            key, margin = rows[0][group], value(expr, rows)
            assert (key, margin) == expected
            count, amount = totals.get(key, (0, 0))
            totals[key] = count + 1, amount + margin
    return tuple((key, *totals[key]) for key in sorted(totals))


def check():
    for seed in (0, 73, 8911):
        for n in (1, 4, 9, 17, 41):
            reconcile(*validate(seed, n))
    _, edges, group, expr = validate(93, 8192)

    # Equal capacities qualify. Repeated pitches and cancelling margins count.
    sellers = ((2, 180, 4, 5500), (2, 180, 4, 6500), (1, 180, 4, 7000),
               (3, 210, 4, 8000), (4, 180, 5, 7900))
    pitches = ((180, 47, 4600, 600),) * 2 + ((150, 47, 3000, 500),)
    dates = ((47, 2, -500, 900), (48, 1, 0, 900))
    shuttles = ((4, 1300, 150, 100), (2, 900, 100, 50))
    hand = sellers, pitches, dates, shuttles
    assert reconcile(hand, edges, group, expr) == ((1, 2, 4000), (2, 4, 0))


if __name__ == "__main__":
    check()
