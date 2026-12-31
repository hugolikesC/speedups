"""Exact independent tests on small inputs and factorizable large families."""

import os
import sys
from itertools import product
from random import Random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from candidate import solve


def evaluate(node, choice):
    if type(node) is int:
        return node
    op, a, b = node
    if op == "col":
        return choice[a][b]
    x = evaluate(a, choice)
    y = evaluate(b, choice)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    return x * y


def verify(tables, expr, expected=None):
    if expected is None:
        expected = sum(evaluate(expr, choice) for choice in product(*tables))
    got = solve(tables, expr)
    assert type(got) is int and got == expected, (tables, expr, got, expected)


def examples():
    rows = ((1, 10, -3, 0), (2, -4, 1, 7), (1, 10, -3, 0))
    other = ((0, 0, 3, 4), (0, 0, -1, 8))
    x, y, z = ("col", 0, 0), ("col", 0, 1), ("col", 1, 2)
    verify((rows,), ("*", x, y), 12)
    verify((rows,), ("*", ("+", x, y), ("-", x, y)), -210)
    verify((rows,), ("-", ("*", x, y), ("*", y, x)), 0)
    verify((rows, other, rows), ("*", ("*", x, y), ("+", z, 2)), 216)
    verify((rows, other, rows), -6, -108)
    verify((rows, other), x, 8)
    verify((rows, other), 0, 0)
    verify((rows, ()), x, 0)
    verify(((),), 42, 0)
    verify((other[:1], other), ("*", ("-", x, 3), z), -6)

    # A power can itself be required and also feed a longer product.
    square = ("*", x, x)
    prefix = ("*", square, y)
    powers = ("+", ("+", square, prefix),
              ("+", ("*", prefix, y), ("*", square, square)))
    verify((rows, other), ("*", powers, ("-", z, 1)))
    verify((rows,), powers)
    verify((rows,), ("+", ("*", prefix, ("col", 0, 2)),
                     ("*", prefix, ("col", 0, 3))))
    deep = x
    for _ in range(31):
        deep = ("*", -1, deep)
    verify((rows,), deep, -4)


def huge_products():
    # Exactly 256 distributed terms. Each of eight local sums equals 384.
    block = ((7, -2, 1, 0), (-3, 1, 0, 6)) * 128
    expr = ("+", ("col", 0, 0), ("col", 0, 1))
    for i in range(1, 8):
        expr = ("*", expr, ("+", ("col", i, 0), ("col", i, 1)))
    verify((block,) * 8, expr, 384**8)

    # The highest field holds exponent 64 at the 127-node limit.
    edge = ((0, 0, 0, -1_000_000), (0, 0, 0, 1_000_000))
    power = ("col", 7, 3)
    for _ in range(6):
        power = ("*", power, power)
    verify((block,) * 7 + (edge,), power, 256**7 * 2 * 1_000_000**64)
    verify((block,) * 8, -2, -2 * 256**8)


def exponent_boundaries():
    rows = ((-1_000_000, 3, 0, -5), (0, -7, -9, 11), (37, 13, 2, 7))
    columns = tuple(("col", 0, i) for i in range(4))

    # All 256 distributed terms refer to correlated fields of one row.
    a, b, c, d = columns
    mixed = ("+", ("-", a, b), ("-", c, d))
    squared = ("*", mixed, mixed)
    verify((rows,), ("*", squared, squared),
           sum((w - x + y - z) ** 4 for w, x, y, z in rows))

    def multiply(factors):
        if len(factors) == 1:
            return factors[0]
        middle = len(factors) // 2
        return "*", multiply(factors[:middle]), multiply(factors[middle:])

    for x in columns:
        verify((rows,), multiply((x,) * 64))
        verify((rows,), ("+", multiply((x,) * 63), x))
    for count in range(1, 5):
        factors = columns[:count] * 5
        verify((rows,), multiply(factors))
        verify((rows,), ("-", multiply(factors), multiply(factors[:-1])))


def seeded(seed):
    rng = Random(seed)
    tables = []
    for _ in range(rng.randrange(1, 5)):
        rows = []
        for _ in range(rng.randrange(1, 4)):
            if rows and rng.randrange(5) == 0:
                rows.append(rows[0])
            else:
                rows.append(tuple(rng.randrange(-7, 8) for _ in range(4)))
        tables.append(tuple(rows))

    def formula(depth):
        if depth == 0 or rng.randrange(9) == 0:
            if rng.randrange(4) == 0:
                return rng.choice((-1_000_000, -3, -1, 0, 1, 2, 1_000_000))
            return "col", rng.randrange(len(tables)), rng.randrange(4)
        a = formula(depth - 1)
        b = a if rng.randrange(6) == 0 else formula(depth - 1)
        return rng.choice(("+", "-", "*", "*")), a, b

    # Four binary levels allow at most 256 terms before collecting.
    verify(tuple(tables), formula(4))


if __name__ == "__main__":
    examples()
    huge_products()
    exponent_boundaries()
    for seed in range(512):
        seeded(seed)
    print("Hand cases and 512 seeded comparisons passed")
