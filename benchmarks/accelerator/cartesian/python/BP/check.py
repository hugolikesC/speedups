"""Direct tiny Cartesian comparisons and closed-form checks of large products."""

import os
import sys
from itertools import product
from random import Random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from candidate import solve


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
    assert op == "*"
    return x * y


def shape(expr, count):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    op, left, right = expr
    if op == "col":
        assert 0 <= left < count and 0 <= right < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    n1, d1, w1 = shape(left, count)
    n2, d2, w2 = shape(right, count)
    return 1 + n1 + n2, 1 + max(d1, d2), w1 * w2 if op == "*" else w1 + w2


def compare(tables, expr, expected=None):
    nodes, depth, width = shape(expr, len(tables))
    assert nodes <= 127 and depth <= 32 and width <= 256
    if expected is None:
        expected = sum(evaluate(expr, rows) for rows in product(*tables))
    actual = solve(tables, expr)
    assert type(actual) is int and actual == expected, (expr, actual, expected)


def random_case(seed):
    rng = Random(seed)
    count = rng.randint(1, 4)
    tables = []
    for _ in range(count):
        rows = []
        for _ in range(rng.randint(1, 4)):
            if rows and rng.randrange(6) == 0:
                rows.append(rows[-1])
            else:
                a, b = rng.randint(-3, 3), rng.randint(-3, 3)
                rows.append((a, b, a * b, a - b))
        tables.append(tuple(rows))

    def draw(leaves):
        if leaves == 1:
            if rng.randrange(5) == 0:
                return rng.randint(-3, 3)
            return "col", rng.randrange(count), rng.randrange(4)
        op = rng.choice(("+", "-", "*", "*"))
        if leaves % 2 == 0 and rng.randrange(7) == 0:
            same = draw(leaves // 2)
            return op, same, same
        split = rng.randrange(1, leaves)
        return op, draw(split), draw(leaves - split)

    # Even the largest additive expansion of 14 leaves has only 162 terms.
    return tuple(tables), draw(rng.randint(2, 14))


def hand_checks():
    x, y, z = ("col", 0, 0), ("col", 0, 1), ("col", 1, 0)
    a = ((2, 5, 0, 1), (-2, 3, 0, -2), (2, 5, 0, 1))
    b = ((3, 0, 1, 4), (-1, 0, 2, 5))
    compare((a, b), -7, -42)
    compare((a, ()), x, 0)
    compare(((), b), 12, 0)
    compare((a, b), ("*", x, y), 28)
    compare((a, b), ("*", x, x), 24)
    compare((a, b), ("+", x, z), 10)
    compare((a, b), ("*", ("+", x, z), ("+", y, z)), 88)
    compare((a, b), ("*", ("+", x, z), ("-", x, z)), -6)
    compare((a, b), ("*", ("*", x, z), ("*", y, z)), 140)
    compare((a, b), ("*", ("-", ("+", z, x), ("+", x, z)), x), 0)
    compare((a, b[:1]), ("*", x, ("-", z, 3)), 0)
    compare((a, b), ("*", ("-", x, x), ("+", x, y)), 0)
    compare((a, b), ("*", ("+", x, 3), ("-", z, ("*", x, y))))
    opposite = ((1, 1, 1, 1), (-1, -1, -1, -1))
    compare((opposite,), ("*", x, y), 2)
    compare((a, b), ("+", ("-", ("*", x, y), ("*", y, x)), z), 6)

    # An interior product must close four tables while keeping four others.
    small = tuple(((i - 3, 2, 0, 0), (1, -i, 2, 1)) for i in range(8))
    factors = []
    for field, step in ((0, 1), (1, 1), (2, 2)):
        factor = ("col", 0, field)
        for i in range(step, 8, step):
            factor = "+", factor, ("col", i, field)
        factors.append(factor)
    compare(small, ("*", ("*", factors[0], factors[1]), factors[2]))

    # 4096**8 assignments. The high field reaches the maximum exponent, 64.
    rows = ((1, 2, 3, 1_000_000), (-1, 1, 4, -1_000_000)) * 2048
    tables = (rows,) * 8
    power = ("col", 7, 3)
    for _ in range(6):
        power = "*", power, power
    compare(tables, power, 4096**8 * 1_000_000**64)
    compare(tables, ("-", power[1], power[2]), 0)
    compare(tables, -1_000_000, -1_000_000 * 4096**8)

    # Eight independent binomials would distribute into 256 terms.
    expr = 1
    for i in range(8):
        expr = "*", expr, ("+", ("col", i, 0), ("col", i, 1))
    compare(tables, expr, (3 * 2048)**8)


if __name__ == "__main__":
    hand_checks()
    for seed in range(512):
        compare(*random_case(seed))
    print("All hand checks and 512 seeded exhaustive comparisons passed.")
