"""Direct expression evaluation on tiny products and exact larger identities."""

import os
import sys
from itertools import product
from random import Random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from candidate import solve


def evaluate(expr, choice):
    if type(expr) is int:
        return expr
    op, left, right = expr
    if op == "col":
        return choice[left][right]
    a = evaluate(left, choice)
    b = evaluate(right, choice)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    assert op == "*"
    return a * b


def compare(tables, expr, expected=None):
    answer = sum(evaluate(expr, rows) for rows in product(*tables))
    if expected is not None:
        assert answer == expected, (answer, expected, expr)
    result = solve(tables, expr)
    assert type(result) is int and result == answer, (tables, expr, result, answer)


def examples():
    x, y, z, w = (("col", 0, i) for i in range(4))
    first = ((2, -3, 4, 0), (-2, 3, 4, 0))
    other = ((7, -1, 0, 5),) * 3
    tables = (first, other)
    compare(((),), x, 0)
    compare((first, ()), 13, 0)
    compare((first, ()), ("*", x, y), 0)
    compare(tables, -11, -66)
    compare(tables, ("+", ("*", 5, 7), 3), 228)
    compare(tables, z, 24)
    compare(tables, ("*", x, y), -36)
    compare(tables, ("*", x, x), 24)
    compare(tables, ("*", ("*", x, y), z), -144)
    compare(tables, ("*", ("*", x, y), ("*", x, y)), 216)
    compare(tables, ("-", ("*", x, y), ("*", y, x)), 0)
    compare(tables, ("*", ("+", x, y), ("-", x, y)), -30)
    compare(tables, ("*", ("+", x, w), ("col", 1, 0)), 0)
    compare(tables, ("*", ("*", x, y), ("*", z, ("*", x, y))), 864)
    compare((other,), ("*", ("*", x, w), ("*", y, ("*", x, w))))
    expr = x
    for _ in range(30):
        expr = ("-", 5, expr)
    compare(tables, expr, 0)

    # Eight sums of two different fields distribute to exactly 256 terms.
    expr = 1
    for i in range(8):
        expr = ("*", expr, ("+", ("col", i, 0), ("col", i, 1)))
    compare((((2, -1, 0, 3), (4, 5, 6, 7)),) * 8, expr, 10 ** 8)


def large_product():
    # No enumeration. Each table has as many positive as negative final fields.
    rows = ((0, 0, 0, 10**6), (0, 0, 0, -(10**6))) * 256
    tables = (rows,) * 8
    size = 512 ** 8
    assert size > 2 ** 64
    assert solve(tables, -19) == -19 * size
    expr = ("col", 7, 3)
    assert solve(tables, expr) == 0
    for _ in range(6):
        expr = ("*", expr, expr)
    # 127 expression nodes and all 64 leaves in the last packed field.
    actual = solve(tables, expr)
    assert type(actual) is int and actual == size * 10 ** 384


def tiny(seed):
    rng = Random(seed)
    count = rng.randrange(1, 5)
    numbers = (-10**6, -7, -2, -1, 0, 1, 3, 8, 10**6)
    tables = tuple(
        tuple(tuple(rng.choice(numbers) for _ in range(4))
              for _ in range(rng.randrange(1, 4)))
        for _ in range(count)
    )

    def generate(depth):
        if depth == 0 or rng.randrange(6) == 0:
            if rng.randrange(4) == 0:
                return rng.choice(numbers)
            return "col", rng.randrange(count), rng.randrange(4)
        op = rng.choice(("+", "-", "*", "*", "*"))
        return op, generate(depth - 1), generate(depth - 1)

    # With four binary levels the maximum distributed length is 256.
    compare(tables, generate(4))


if __name__ == "__main__":
    examples()
    large_product()
    for seed in range(256):
        tiny(seed)
