"""Verify expression limits and compare with seat-by-seat probabilities."""

from fractions import Fraction
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def shape(expr):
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
    m, h, i = shape(a)
    n, k, j = shape(b)
    return 1 + m + n, 1 + max(h, k), i * j if op == "*" else i + j


def value(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    left, right = value(a, rows), value(b, rows)
    if op == "*":
        return left * right
    if op == "-":
        return left - right
    return left + right


def direct(venue, production, forecast):
    total = Fraction(0)
    for k in (0, 2):
        runs = venue[k] - production[k]
        seats = venue[k + 1] - production[k + 1]
        p = Fraction(forecast[k], 100) * Fraction(forecast[k + 1], 100)
        for seat in range(seats):
            chance = 1 - p
            if seat > 0:
                chance *= p
            if seat + 1 < seats:
                chance *= p
            total += chance * runs
    return total * 10**12


def check(seed, n):
    job = generate(seed, n)
    assert type(job) is tuple and len(job) == 2 and job == generate(seed, n)
    tables, expr = job
    assert type(tables) is tuple and len(tables) == 3
    assert tuple(map(len, tables)) == ((n + 7) // 8, (n + 63) // 64, n)
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= 65536
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and 0 <= x <= 1_000_000 for x in row)
    venues, productions, forecasts = tables
    for k in range(4):
        remaining = min(v[k] for v in venues) - max(p[k] for p in productions)
        assert remaining >= (2 if k % 2 else 1)
    assert all(0 <= r <= f <= 100 and 0 <= b <= a <= 100 for f, a, r, b in forecasts)
    nodes, depth, terms = shape(expr)
    assert nodes <= 127 and depth <= 32 and terms <= 64
    if n <= 65:
        predicted = reference = 0
        for rows in product(*tables):
            actual = value(expr, rows)
            expected = direct(*rows)
            assert type(actual) is int and actual == expected
            predicted += actual
            reference += expected
        assert predicted == reference
    return expr


def hand_check(expr):
    # Only one run of four front seats is uncertain. All rear seats are sold.
    outcomes = tuple(product((0, 1), repeat=4))
    stranded = 0
    for seats in outcomes:
        padded = (1,) + seats + (1,)
        stranded += sum(padded[i:i+3] == (1, 0, 1) for i in range(4))
    rows = ((2, 6, 4, 8), (1, 2, 1, 3), (50, 100, 100, 100))
    assert value(expr, rows) == 750_000_000_000 == Fraction(stranded, len(outcomes)) * 10**12
    assert value(expr, rows[:2] + ((100, 100, 100, 100),)) == 0


if __name__ == "__main__":
    for seed in (1, 2, 79):
        for n in (1, 9, 17):
            check(seed, n)
    check(163, 65)
    hand_check(check(31, 8192))
