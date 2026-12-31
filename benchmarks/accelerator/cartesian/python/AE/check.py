"""Compare exact sums with direct evaluation and closed-form identities."""

import sys
from itertools import product
from math import factorial
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def value(expr, rows):
    if type(expr) is int:
        return expr
    op, left, right = expr
    if op == "col":
        return rows[left][right]
    a = value(left, rows)
    b = value(right, rows)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    assert op == "*"
    return a * b


def verify(tables, expr, expected=None):
    if expected is None:
        expected = sum(value(expr, rows) for rows in product(*tables))
    result = solve(tables, expr)
    assert type(result) is int and result == expected, (expr, result, expected)


def column(i, k):
    return "col", i, k


def multiply(expressions):
    result, *rest = expressions
    for expr in rest:
        result = "*", result, expr
    return result


def fixed():
    a = ((2, 5, -4, 1), (-2, -5, -4, 1))
    b = ((3, 1, 0, 0), (3, 1, 0, 0), (1, -1, 0, 0))
    c = ((8, 0, 0, 0), (-3, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0))
    tables = (a, b, c)
    x, y, z = (column(i, 0) for i in range(3))
    verify((a, (), c), x, 0)
    verify(((),), 7, 0)
    verify(tables, -11, -264)
    verify(tables, ("-", 17, 27), -240)
    verify(tables, x, 0)
    verify(tables, y, 56)
    verify(tables, ("*", x, x), 96)
    verify(tables, ("*", x, column(0, 1)), 240)
    verify(tables, ("-", y, z), 26)
    verify(tables, ("+", ("*", ("-", x, x), y), z), 30)
    verify(tables, ("-", ("*", x, ("+", y, z)), ("*", x, ("+", z, y))), 0)
    verify(tables, ("*", ("+", x, y), ("-", x, z)))
    verify(tables, ("+", ("*", 0, ("+", x, y)), ("*", y, z)))
    verify(tables, ("*", ("+", x, y), ("-", column(0, 1), column(1, 1))))

    # All 256 additive terms remain possible and every adjacent pair shares a table.
    ring = tuple(((i + 1, i - 1, 1, 2), (-i, 2, -1, 0)) for i in range(8))
    expr = multiply(("+", column(i, 0), column((i + 1) % 8, 1)) for i in range(8))
    verify(ring, expr)


def huge():
    # Opposite signs cancel separately, but their within-row products are positive.
    tables = tuple(((i, 2, 0, -1_000_000), (-i, -2, 0, 1_000_000)) * 512
                   for i in range(1, 9))
    count = 1024 ** 8
    expr = multiply(("*", column(i, 0), column(i, 1)) for i in range(8))
    verify(tables, expr, count * 2 ** 8 * factorial(8))
    verify(tables, ("+", expr, 1), count * (2 ** 8 * factorial(8) + 1))
    verify(tables, -1_000_000, -1_000_000 * count)
    # Each factor sums to its table length. No cross-table terms are needed.
    separate = multiply(("+", column(i, 0), 1) for i in range(8))
    verify(tables, separate, count)
    # All 256 distributed terms coincide on one repeated field.
    repeated = multiply(("+", column(0, 0), column(0, 0)) for _ in range(8))
    verify(tables, repeated, count * 256)
    # Exactly 127 nodes and exponent 64 in the highest numbered field.
    power = column(7, 3)
    for _ in range(6):
        power = "*", power, power
    verify(tables, power, count * 1_000_000 ** 64)


def seeded(seed):
    rng = Random(seed)
    tables = []
    for _ in range(rng.randint(1, 5)):
        rows = []
        for _ in range(rng.randint(1, 3)):
            if rows and rng.randrange(4) == 0:
                rows.append(rng.choice(rows))
            else:
                v = rng.randint(-6, 6)
                rows.append((v, 2 * v, rng.randint(-3, 3), rng.choice((0, 2, -1_000_000))))
        tables.append(tuple(rows))

    def expression(leaves):
        if leaves == 1:
            if rng.randrange(5) == 0:
                return rng.randint(-5, 5)
            return column(rng.randrange(len(tables)), rng.randrange(4))
        cut = rng.randrange(1, leaves)
        return rng.choice(("+", "-", "*", "*")), expression(cut), expression(leaves - cut)

    # Even the largest expansion of fourteen leaves has only 162 terms.
    verify(tuple(tables), expression(rng.randint(1, 14)))


if __name__ == "__main__":
    fixed()
    huge()
    for seed in range(512):
        seeded(seed)
    print("Fixed cases, large products and 512 seeded comparisons passed.")
