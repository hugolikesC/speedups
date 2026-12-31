"""Validate the workload and compare small cases with a per-second water ledger."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


def shape(node):
    if type(node) is int:
        assert -1_000_000 <= node <= 1_000_000
        return 1, 1, 1
    assert type(node) is tuple and len(node) == 3
    op, a, b = node
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < 2
        assert type(b) is int and 0 <= b < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    na, da, ta = shape(a)
    nb, db, tb = shape(b)
    terms = ta * tb if op == "*" else ta + tb
    return 1 + na + nb, 1 + max(da, db), terms


def evaluate(node, rows):
    if type(node) is int:
        return node
    op, a, b = node
    if op == "col":
        return rows[a][b]
    x, y = evaluate(a, rows), evaluate(b, rows)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    return x * y


def ledger(tray, pulse):
    outlets, rate, change, lag = tray
    duration, pump_delay, setting, recovered = pulse
    for _ in range(abs(setting)):
        rate += change if setting > 0 else -change
    delivered = 0
    for second in range(duration):
        if second >= pump_delay + lag:
            delivered += outlets * rate * 1000
    returned = delivered * recovered // 1000
    return delivered - returned


def validate(seed, n):
    data = generate(seed, n)
    assert type(data) is tuple and len(data) == 2 and data == generate(seed, n)
    tables, expr = data
    assert type(tables) is tuple and len(tables) == 2
    for table in tables:
        assert type(table) is tuple and len(table) == n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -1_000_000 <= x <= 1_000_000 for x in row)
    nodes, depth, terms = shape(expr)
    assert nodes <= 127 and depth <= 32 and terms == 12

    trays, pulses = tables
    assert all(count > 0 and flow > 2 * slope > 0 and lag >= 0
               for count, flow, slope, lag in trays)
    longest_lag = max(tray[3] for tray in trays)
    assert all(duration > start + longest_lag and start >= 0 and
               -2 <= setting <= 2 and 0 <= recovered <= 1000
               for duration, start, setting, recovered in pulses)
    if n <= 8:
        total = actual = 0
        for tray in trays:
            for pulse in pulses:
                expected = ledger(tray, pulse)
                got = evaluate(expr, (tray, pulse))
                assert type(got) is int and got == expected
                total += expected
                actual += got
        assert actual == total > 0


if __name__ == "__main__":
    _, formula = generate(1, 1)
    for pulse, expected in (((40, 3, -2, 375), 66_500_000), ((30, 2, 2, 0), 87_360_000)):
        tray = (8, 400, 10, 2)
        assert evaluate(formula, (tray, pulse)) == ledger(tray, pulse) == expected
    for seed in range(24):
        for size in (1, 2, 5, 8):
            validate(seed, size)
    validate(204, 8192)
    for size in (0, 8193, True):
        try:
            generate(7, size)
        except ValueError:
            continue
        raise AssertionError(size)
    print("Hand calculations, tiny ledgers and maximum-size input passed")
