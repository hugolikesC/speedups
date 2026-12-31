"""Check the expression against explicit, mutually exclusive repair categories."""

import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def dimensions(node):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 1
    assert type(node) is tuple and len(node) == 3
    op, x, y = node
    assert type(op) is str
    if op == "col":
        assert type(x) is int and type(y) is int and 0 <= x < 3 and 0 <= y < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    nx, dx, tx = dimensions(x)
    ny, dy, ty = dimensions(y)
    return nx + ny + 1, max(dx, dy) + 1, tx * ty if op == "*" else tx + ty


def evaluate(node, choice):
    if type(node) is int:
        return node
    op, x, y = node
    if op == "col":
        return choice[x][y]
    a, b = evaluate(x, choice), evaluate(y, choice)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    return a * b


def direct(tickets, times, roster):
    bikes, flats, worn, both = tickets
    inspection, setup, tube, tyre = times
    people, absent, shift, pauses = roster
    remaining = sum(shift - pauses for _ in range(people - absent))
    remaining -= bikes * inspection
    remaining -= (flats - both) * (setup + tube)
    remaining -= (worn - both) * (setup + tyre)
    remaining -= both * (setup + tube + tyre)
    return remaining


def check(seed, n):
    batch = generate(seed, n)
    assert type(batch) is tuple and len(batch) == 2
    assert generate(seed, n) == batch
    tables, expr = batch
    assert type(tables) is tuple and len(tables) == 3
    for table in tables:
        assert type(table) is tuple and len(table) == n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and 0 <= v <= 1_000_000 for v in row)
    for bikes, flats, worn, both in tables[0]:
        assert both <= min(flats, worn) and flats + worn - both <= 2 * bikes
    assert all(min(row) > 0 for row in tables[1])
    for people, absent, shift, pauses in tables[2]:
        assert absent < people and pauses < shift
        assert pauses == (45 if shift == 480 else 30)

    nodes, depth, terms = dimensions(expr)
    assert nodes <= 127 and depth <= 32 and terms == 10
    if n <= 5:
        actual = expected = 0
        for choice in product(*tables):
            delta = evaluate(expr, choice)
            minutes = direct(*choice)
            assert delta == minutes
            actual += delta
            expected += minutes
        assert actual == expected
    return expr


def main():
    for seed in range(12):
        for n in (1, 2, 5):
            check(seed, n)
    assert len({generate(i, 3)[0] for i in range(4)}) > 1
    expr = check(76, 8192)
    times, crew = (5, 8, 4, 6), (2, 1, 480, 30)
    assert evaluate(expr, ((2, 1, 1, 1), times, crew)) == 422
    assert evaluate(expr, ((2, 1, 1, 0), times, crew)) == 414
    assert evaluate(expr, ((90, 0, 0, 0), times, crew)) == 0
    assert evaluate(expr, ((91, 0, 0, 0), times, crew)) == -5
    print("Passed tiny shift comparisons, hand examples and maximum-size generation.")


if __name__ == "__main__":
    main()
