"""Validate the expression grammar and compare complete editing scenarios."""

import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def inspect(expr, fields):
    if type(expr) is int:
        assert -1000000 <= expr <= 1000000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, x, y = expr
    assert type(op) is str
    if op == "col":
        assert type(x) is int and type(y) is int
        assert 0 <= x < 4 and 0 <= y < 4
        fields.add((x, y))
        return 1, 1, 1
    assert op in ("+", "-", "*")
    nx, dx, tx = inspect(x, fields)
    ny, dy, ty = inspect(y, fields)
    terms = tx * ty if op == "*" else tx + ty
    return 1 + nx + ny, 1 + max(dx, dy), terms


def evaluate(expr, choice):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return choice[a][b]
    left, right = evaluate(a, choice), evaluate(b, choice)
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    return left * right


def direct(day, camera_a, camera_b, job):
    suites, edit_days, staging_copies, staging_days = job
    before = after = 0
    for (seconds, fast), profile in zip((day[:2], day[2:]), (camera_a, camera_b)):
        base_rate, fast_rate, speed, proxy_rate = profile
        master = seconds * base_rate + fast * (fast_rate - base_rate)
        proxy = (seconds + fast * (speed - 1)) * proxy_rate
        before += suites * master * edit_days
        after += staging_copies * master * staging_days
        after += suites * proxy * edit_days
    return before - after


def check(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 2
    assert result == generate(seed, n)
    tables, expr = result
    assert type(tables) is tuple and len(tables) == 4
    assert tuple(map(len, tables)) == (n, (n + 7) // 8, (n + 11) // 12, (n + 3) // 4)
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= 8192
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and 0 <= x <= 1000000 for x in row)
    for a, fast_a, b, fast_b in tables[0]:
        assert fast_a <= a and fast_b <= b <= a
    for profiles in tables[1:3]:
        for base, fast, speed, proxy in profiles:
            assert 0 < proxy < base < fast <= base * speed
    for suites, days, copies, keep in tables[3]:
        assert suites > 0 and copies > 0 and 1 <= keep <= days

    fields = set()
    nodes, depth, terms = inspect(expr, fields)
    assert nodes <= 127 and depth <= 32 and terms == 18
    assert len(fields) == 16
    if n <= 17:
        expected = actual = 0
        for choice in product(*tables):
            observed = evaluate(expr, choice)
            reference = direct(*choice)
            assert observed == reference
            expected += reference
            actual += observed
        assert actual == expected
    return expr


def main():
    for seed in (1, 6, 31, 289):
        for n in (1, 4, 9, 17):
            check(seed, n)
    expr = check(943, 8192)
    # Hand calculation with 7,680 MB of masters and 336 MB of proxies.
    media = ((40, 10, 20, 8), (100, 300, 4, 4), (60, 120, 2, 2))
    assert evaluate(expr, media + ((2, 5, 1, 3),)) == 50400
    assert evaluate(expr, media + ((1, 2, 1, 2),)) == -672
    print("Generator, formula and direct checks passed")


if __name__ == "__main__":
    main()
