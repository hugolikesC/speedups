"""Validate the algebra and compare it with minute-by-minute boarding."""

from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def shape(expr):
    if type(expr) is int:
        assert -1000000 <= expr <= 1000000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, left, right = expr
    assert type(op) is str
    if op == "col":
        assert type(left) is int and 0 <= left < 2
        assert type(right) is int and 0 <= right < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    ln, ld, lt = shape(left)
    rn, rd, rt = shape(right)
    terms = lt * rt if op == "*" else lt + rt
    return 1 + ln + rn, 1 + max(ld, rd), terms


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, left, right = expr
    if op == "col":
        return rows[left][right]
    a, b = evaluate(left, rows), evaluate(right, rows)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    assert op == "*"
    return a * b


def validate(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 2
    assert result == generate(seed, n)
    tables, expr = result
    assert type(tables) is tuple and len(tables) == 2
    assert tuple(map(len, tables)) == (n, max(1, 2 * n // 5))
    for i, table in enumerate(tables):
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -1000000 <= x <= 1000000 for x in row)
            previous, departure, flow, days = row
            assert 0 <= previous < departure < 1440
            assert 1 <= flow <= 9 and 1 <= days <= (5, 2)[i]
    nodes, depth, terms = shape(expr)
    assert nodes <= 127 and depth <= 32 and terms == 52
    return tables, expr


def direct(left, right):
    a, b, weekday_flow, weekday_days = left
    c, d, weekend_flow, weekend_days = right
    squares = 0
    for weekday_arrival in range(a + 1, b + 1):
        first_wait = b - weekday_arrival
        for weekend_arrival in range(c + 1, d + 1):
            second_wait = d - weekend_arrival
            squares += (first_wait - second_wait) ** 2
    return 6 * squares * weekday_flow * weekday_days * weekend_flow * weekend_days


def main():
    for seed in (0, 1, 2, 13, 47, 218):
        for n in (1, 2, 5, 9, 16):
            tables, expr = validate(seed, n)
            actual = expected = 0
            for rows in product(*tables):
                value = evaluate(expr, rows)
                reference = direct(*rows)
                assert type(value) is int and value == reference
                actual += value
                expected += reference
            assert actual == expected

    tables, expr = validate(39, 8192)
    assert generate(0, 9) != generate(1, 9)
    for table in tables:
        assert len({r[1] - r[0] for r in table}) > 4
    # One-minute gaps produce zero waits. Equal longer gaps still have spread.
    assert evaluate(expr, ((500, 501, 2, 1), (920, 921, 1, 2))) == 0
    assert evaluate(expr, ((480, 482, 1, 1), (660, 662, 1, 1))) == 12
    assert evaluate(expr, ((400, 402, 2, 3), (700, 703, 1, 2))) == 504
    for invalid in (0, 8193):
        try:
            generate(7, invalid)
        except ValueError:
            continue
        raise AssertionError("invalid size accepted")


if __name__ == "__main__":
    main()
