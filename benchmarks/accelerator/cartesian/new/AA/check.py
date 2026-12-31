"""Check the generator and compare against exact power calculations in watts."""

import sys
from fractions import Fraction
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def inspect(node):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 1
    assert type(node) is tuple and len(node) == 3
    op, left, right = node
    assert type(op) is str
    if op == "col":
        assert type(left) is type(right) is int
        assert 0 <= left < 2 and 0 <= right < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    n1, d1, t1 = inspect(left)
    n2, d2, t2 = inspect(right)
    return 1 + n1 + n2, 1 + max(d1, d2), t1 * t2 if op == "*" else t1 + t2


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, x, y = expr
    if op == "col":
        return rows[x][y]
    a, b = evaluate(x, rows), evaluate(y, rows)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    return a * b


def watts_squared(reading, fit):
    outlet, inlet, flow, reference = reading
    gp, bp, gq, bq = fit
    raw_pa = (outlet - inlet) * 1000
    raw_m3s = Fraction(flow, 10**6)
    pressure = raw_pa * Fraction(gp, 1000) + bp
    delivery = raw_m3s * Fraction(gq, 1000) + Fraction(bq, 10**9)
    delta_watts = pressure * delivery - Fraction(reference, 1000)
    return delta_watts**2


def check(seed, n):
    job = generate(seed, n)
    assert type(job) is tuple and len(job) == 2 and job == generate(seed, n)
    tables, expr = job
    assert type(tables) is tuple and len(tables) == 2
    assert tuple(map(len, tables)) == (n, (n + 3) // 4)
    for table in tables:
        assert type(table) is tuple
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)

    readings, fits = tables
    for outlet, inlet, flow, ref in readings:
        assert outlet > inlet > 0 and flow > 0 and ref > 0
    for gp, bp, gq, bq in fits:
        assert abs(5000 * (gp - 1000) + bp) <= 2000
        assert abs(80 * (gq - 1000) + bq) <= 120
    nodes, depth, terms = inspect(expr)
    assert nodes <= 127 and depth <= 32 and terms == 49

    if n <= 13:
        total = 0
        direct = Fraction(0)
        for pair in product(*tables):
            value = evaluate(expr, pair)
            actual = watts_squared(*pair)
            assert value == actual * 10**18
            total += value
            direct += actual
        assert total == direct * 10**18
    else:
        ends = ((readings[0], fits[-1]), (readings[-1], fits[0]))
        for pair in ends:
            assert evaluate(expr, pair) == watts_squared(*pair) * 10**18
    return expr


def main():
    for seed in (2, 11, 76):
        for n in (1, 4, 7, 13):
            check(seed, n)
    expr = check(81, 8192)
    assert generate(2, 13)[0] != generate(11, 13)[0]

    # Both offsets cancel non-unit gains at the two reference points.
    reading = (5100, 100, 80, 400_000)
    assert evaluate(expr, (reading, (1002, -10_000, 995, 400))) == 0
    assert evaluate(expr, (reading, (1002, -9900, 995, 410))) == 58_001_000**2
    for invalid in (0, 8193, True):
        try:
            generate(1, invalid)
        except ValueError:
            continue
        raise AssertionError("Invalid sample count accepted")
    print("All generator and exact unit checks passed.")


if __name__ == "__main__":
    main()
