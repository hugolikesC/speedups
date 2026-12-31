"""Check the symbolic sum against explicit weekly routes on small inputs."""

import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def shape(expr, used):
    if type(expr) is int:
        assert -1_000_000 <= expr <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, x, y = expr
    assert type(op) is str
    if op == "col":
        assert type(x) is int and 0 <= x < 3
        assert type(y) is int and 0 <= y < 4
        used.add((x, y))
        return 1, 1, 1
    assert op in ("+", "-", "*")
    nx, dx, tx = shape(x, used)
    ny, dy, ty = shape(y, used)
    terms = tx * ty if op == "*" else tx + ty
    return nx + ny + 1, 1 + max(dx, dy), terms


def calculate(expr, rows):
    if type(expr) is int:
        return expr
    op, x, y = expr
    if op == "col":
        return rows[x][y]
    a = calculate(x, rows)
    b = calculate(y, rows)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    assert op == "*"
    return a * b


def routes(service, layout, roster):
    # Simulate each shift, including front-only trips that cancel in the formula.
    x, *counts = service
    rear = tuple(2400 + layout[0] + offset for offset in layout[1:])
    full, water, dishes, supplies = roster
    shifts = (((0, 1, 2),) * full + ((0,),) * water + ((1,),) * dishes
              + ((2,),) * supplies + ((),) * (14 - sum(roster)))
    assert len(shifts) == 14
    before = after = 0
    for posts in shifts:
        for task, visits in enumerate(counts):
            destination = rear[task] if task in posts else -150
            before += visits * 2 * abs(x - (-150))
            after += visits * 2 * abs(x - destination)
    return before - after


def check(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 2
    assert result == generate(seed, n)
    tables, expr = result
    assert type(tables) is tuple and len(tables) == 3
    assert tuple(map(len, tables)) == (n, (n + 15) // 16, (n + 31) // 32)
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= 65536
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -1_000_000 <= x <= 1_000_000 for x in row)
    for x, water, dishes, supplies in tables[0]:
        assert x in range(100, 2400, 200) and min(water, dishes, supplies) >= 0
    for approach, *offsets in tables[1]:
        a, b, c = sorted(offsets)
        assert approach >= 0 and 0 < a < b < c and b - a == c - b
    assert all(min(row) >= 0 and sum(row) <= 14 for row in tables[2])

    used = set()
    nodes, depth, terms = shape(expr, used)
    assert nodes <= 127 and depth <= 32 and terms <= 64
    assert used == set(product(range(3), range(4)))
    if n <= 65:
        direct = symbolic = 0
        for rows in product(*tables):
            actual = calculate(expr, rows)
            expected = routes(*rows)
            assert actual == expected
            direct += expected
            symbolic += actual
        assert direct == symbolic
    return expr


if __name__ == "__main__":
    for seed in (1, 3, 21, 79):
        for size in (1, 6, 16, 17, 32, 33, 65):
            check(seed, size)
    expr = check(5, 8192)
    for x, approach, total in ((100, 100, -73600), (1300, 200, 0), (2300, 100, 67200)):
        sample = ((x, 1, 1, 1), (approach, 50, 150, 250), (4, 1, 2, 1))
        assert calculate(expr, sample) == routes(*sample) == total
    print("All checks passed.")
