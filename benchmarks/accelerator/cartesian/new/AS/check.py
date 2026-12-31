"""Validate the expression and compare it with integration by clock tick."""

import os
import sys
from itertools import product

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


def stats(node, fields):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 1
    assert type(node) is tuple and len(node) == 3
    op, a, b = node
    assert type(op) is str
    if op == "col":
        assert type(a) is type(b) is int and 0 <= a < 2 and 0 <= b < 4
        fields.add((a, b))
        return 1, 1, 1
    assert op in ("+", "-", "*")
    na, da, ta = stats(a, fields)
    nb, db, tb = stats(b, fields)
    return na + nb + 1, max(da, db) + 1, ta * tb if op == "*" else ta + tb


def validate(data, n):
    assert type(data) is tuple and len(data) == 2
    tables, expr = data
    assert type(tables) is tuple and len(tables) == 2
    for table in tables:
        assert type(table) is tuple and len(table) == n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and 0 < v <= 1_000_000 for v in row)

    fields = set()
    nodes, depth, terms = stats(expr, fields)
    assert nodes <= 127 and depth <= 32 and terms <= 64
    assert (nodes, depth, terms) == (39, 7, 49)
    assert fields == set(product(range(2), range(4)))

    lamps, pulses = tables
    assert all(dark < low < mid < high for dark, low, mid, high in lamps)
    # Independent nominal boundary times in milliseconds for each target.
    edges = {151200: (12, 28, 36), 261600: (20, 44, 60), 460800: (8, 40, 80)}
    for low, mid, high, target in pulses:
        boundaries = low, low + mid, low + mid + high
        assert all(abs(a - b) <= 1 for a, b in zip(boundaries, edges[target]))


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


def integrate(lamp, pulse):
    # Accumulate the raw meter signal one millisecond at a time. Subtract
    # the dark reading only after the complete exposure has been collected.
    dark, low, mid, high = lamp
    a, b, c, goal = pulse
    raw = sum(low if t < a else mid if t < a + b else high for t in range(a + b + c))
    return (raw - dark * (a + b + c) - goal) ** 2


def check():
    lamp = (37, 1837, 4237, 7837)
    expr = generate(0, 1)[1]
    assert evaluate(expr, (lamp, (12, 16, 8, 151200))) == 0
    for shifted in ((11, 17, 8, 151200), (13, 15, 8, 151200)):
        assert evaluate(expr, (lamp, shifted)) == 5_760_000
        assert evaluate(expr, (tuple(v + 20 for v in lamp), shifted)) == 5_760_000

    for seed in (0, 7, 29, 106):
        for n in (1, 4, 15):
            data = generate(seed, n)
            validate(data, n)
            assert data == generate(seed, n)
            tables, expr = data
            observed = tuple(evaluate(expr, pair) for pair in product(*tables))
            reference = tuple(integrate(*pair) for pair in product(*tables))
            assert observed == reference and sum(observed) == sum(reference)

    large = generate(112, 8192)
    validate(large, 8192)
    lamps, pulses = large[0]
    assert len(set(lamps)) > 1
    assert len(set(pulses)) < len(pulses)
    assert {p[3] for p in pulses} == {151200, 261600, 460800}
    assert generate(7, 15)[0] != generate(29, 15)[0]
    for bad in (0, 8193):
        try:
            generate(1, bad)
        except ValueError:
            continue
        raise AssertionError(bad)


if __name__ == "__main__":
    check()
