"""Validate the generator and compare tiny schedules with category accounts."""

import random
import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def dimensions(expr):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is type(b) is int and 0 <= a < 3 and 0 <= b < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    nx, dx, tx = dimensions(a)
    ny, dy, ty = dimensions(b)
    return 1 + nx + ny, 1 + max(dx, dy), tx * ty if op == "*" else tx + ty


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    x, y = evaluate(a, rows), evaluate(b, rows)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    return x * y


def validate(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 2
    assert result == generate(seed, n)
    tables, expr = result
    assert type(tables) is tuple and len(tables) == 3
    assert tuple(map(len, tables)) == (n, (n + 3) // 4, (n + 15) // 16)
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
    assert all(0 <= held < cap and fee > 0 and fixed > 0
               for cap, held, fee, fixed in tables[0])
    assert all(min(mix) >= 0 and sum(mix) == 100 for mix in tables[1])
    assert all(0 <= comp < child < reduced < full
               for full, child, reduced, comp in tables[2])
    nodes, depth, terms = dimensions(expr)
    assert nodes <= 127 and depth <= 32 and terms == 11
    return tables, expr


def tiny(seed, n):
    tables, expr = validate(seed, n)
    total = expected = 0
    for trip, mix, card in product(*tables):
        capacity, held, rider, fixed = trip
        # Allocate each available seat across 100 replicas of the departure.
        net = -100 * fixed
        for count, price in zip(mix, card):
            net += (capacity - held) * count * (price - rider)
        value = evaluate(expr, (trip, mix, card))
        assert value == net
        total += value
        expected += net
    assert total == expected
    example = ((30, 5, 500, 50_000), (40, 20, 30, 10), (3000, 1500, 2000, 500))
    assert evaluate(expr, example) == -875_000


if __name__ == "__main__":
    state = random.getstate()
    for seed in (0, 17, 83):
        for n in (1, 4, 5, 16, 17, 33):
            tiny(seed, n)
    validate(17, 8192)
    assert random.getstate() == state
    print("Eighteen small schedules and maximum-size generation passed.")
