"""Structural checks and a direct calculation of predicted and actual positions."""

import random
import sys
from itertools import product
from pathlib import Path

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
        assert type(a) is type(b) is int and 0 <= a < 3 and 0 <= b < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    n1, d1, t1 = shape(a)
    n2, d2, t2 = shape(b)
    terms = t1 * t2 if op == "*" else t1 + t2
    return 1 + n1 + n2, 1 + max(d1, d2), terms


def checked(seed, n):
    data = generate(seed, n)
    assert type(data) is tuple and len(data) == 2
    assert generate(seed, n) == data
    tables, expr = data
    assert type(tables) is tuple and len(tables) == 3
    assert tuple(map(len, tables)) == (n, (n + 1) // 2, (n + 7) // 8)
    for rows in tables:
        assert type(rows) is tuple
        for row in rows:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
            assert row[2] >= 0 and row[3] > 0
    nodes, depth, terms = shape(expr)
    assert nodes == 53 and depth <= 32 and terms == 50
    return data


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    left = evaluate(a, rows)
    right = evaluate(b, rows)
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    return left * right


def direct(motion, tracking, display):
    # Begin at an arbitrary nonzero panel position in micrometres.
    distance = 0
    for axis, initial in enumerate((230_000, -470_000)):
        measured = initial + tracking[axis]
        predicted = measured + motion[axis] * motion[2]
        projected = predicted + display[axis]
        at_controller = initial + motion[axis] * tracking[2]
        at_display = at_controller + motion[axis] * display[2]
        distance += (projected - at_display) ** 2
    return distance * motion[3] * tracking[3] * display[3]


def main():
    state = random.getstate()
    for seed in (0, 7, 81, 105):
        for n in (1, 2, 7, 8, 9, 17):
            tables, expr = checked(seed, n)
            actual = expected = 0
            for rows in product(*tables):
                term = evaluate(expr, rows)
                reference = direct(*rows)
                assert term == reference
                actual += term
                expected += reference
            assert actual == expected

    _, expr = checked(23, 8192)
    # Nonzero timing and positional errors exactly compensate on both axes.
    motion = (500, -200, 36, 4)
    tracking = (2000, -600, 10, 3)
    assert evaluate(expr, (motion, tracking, (-500, 0, 29, 2))) == 0
    assert evaluate(expr, (motion, tracking, (-500, 0, 30, 2))) == 6_960_000
    assert random.getstate() == state


if __name__ == "__main__":
    main()
