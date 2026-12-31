"""Exact small Cartesian checks and independent large identities."""

import sys
from itertools import combinations_with_replacement, permutations, product
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def interpret(rows, node):
    if type(node) is int:
        return node
    op, a, b = node
    if op == "col":
        return rows[a][b]
    x = interpret(rows, a)
    y = interpret(rows, b)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def exact(tables, expr, expected):
    answer = solve(tables, expr)
    assert type(answer) is int and answer == expected, (expr, expected, answer)


def tiny(tables, expr):
    assert prod(map(len, tables)) <= 256
    exact(tables, expr, sum(interpret(rows, expr) for rows in product(*tables)))


def multiply(factors):
    if len(factors) == 1:
        return factors[0]
    mid = len(factors) // 2
    return ("*", multiply(factors[:mid]), multiply(factors[mid:]))


def random_expr(rng, width, leaves):
    if leaves == 1:
        if rng.randrange(4) == 0:
            return rng.randint(-3, 3)
        return ("col", rng.randrange(width), rng.randrange(4))
    left = rng.randrange(1, leaves)
    op = rng.choice(("+", "-", "*", "*"))
    return (op, random_expr(rng, width, left), random_expr(rng, width, leaves - left))


def seeded():
    for seed in range(400):
        rng = Random(seed)
        count = rng.randint(1, 5)
        tables = []
        for _ in range(count):
            rows = []
            for _ in range(rng.randint(1, 3)):
                x, y = rng.randint(-5, 5), rng.randint(-4, 4)
                rows.append((x, y, x - y, x * y))
            if len(rows) > 1 and rng.randrange(4) == 0:
                rows[-1] = rows[0]
            tables.append(tuple(rows))
        # Fourteen leaves allow at most 3**4 * 2 distributed terms.
        expr = random_expr(rng, count, rng.randint(1, 14))
        tiny(tuple(tables), expr)


def identities():
    x, y, z = ("col", 0, 0), ("col", 0, 1), ("col", 1, 0)
    a = ((2, -5, 4, 1), (-2, 5, -7, -3))
    b = ((3, 2, 1, -4),) * 3
    extra = ((0, 0, 0, 0),) * 5
    tables = (a, b, extra)
    exact(tables, 0, 0)
    exact(tables, -7, -210)
    exact(tables, ("*", x, y), -300)
    exact(tables, ("*", x, x), 120)
    exact(tables, ("*", ("+", x, z), ("-", x, z)), -150)
    exact(tables, ("*", ("+", x, 2), ("-", z, 1)), 120)
    exact(tables, ("-", ("*", x, y), ("*", y, x)), 0)
    exact((a, (), extra), x, 0)
    exact(((),), 23, 0)
    exact((b,), ("col", 0, 0), 9)
    exact((extra, b, a), ("col", 1, 0), 90)
    exact(tables, ("*", ("-", 3, 3), x), 0)
    exact(tables, ("*", ("+", -2, 3), ("-", z, 5)), -60)

    for degree in range(1, 7):
        for fields in combinations_with_replacement(range(4), degree):
            expr = multiply(tuple(("col", 0, k) for k in fields))
            tiny((a,), expr)

    expr = 1
    for _ in range(31):
        expr = ("-", x, expr)
    tiny(tables, expr)


def overlap():
    # Successive factors can bridge two previously separate groups.
    data = tuple(((i - 4, i + 5, 3, -1), (2, -1, i, 0)) for i in range(8))
    ring = tuple(("+", ("col", i, 0), ("col", (i + 1) % 8, 1)) for i in range(8))
    expr = multiply(ring[::2] + ring[1::2])
    tiny(data, expr)
    tiny(tuple(table[:1] for table in data), expr)
    factors = (ring[0], ring[2], ring[1], ("col", 1, 2))
    for order in permutations(factors):
        tiny(data[:5], multiply(order))


def large():
    # A maximal 127-node expression, using the last column of the last table.
    low = ((1, 1, 1, 1),) * 64
    last = ((1, 1, 1, -1000000), (1, 1, 1, 1000000))
    power = multiply((("col", 7, 3),) * 64)
    exact((low,) * 7 + (last,), power, 64**7 * 2 * 1000000**64)

    # Both formulas have 256 distributed terms. The second reuses a table
    # in each half and therefore requires products within physical rows.
    data = tuple(((i + 1, 2, 0, 0), (2, -1, 0, 0)) * 1024 for i in range(8))
    sums = tuple(("+", ("col", i, 0), ("col", i, 1)) for i in range(8))
    exact(data, multiply(sums), prod(1024 * (i + 4) for i in range(8)))
    squared = prod(1024 * ((i + 3)**2 + 1) for i in range(4))
    exact(data, multiply(sums[:4] * 2), squared * 2048**4)
    exact(data, -1, -(2048**8))
    exact(data, multiply(sums), prod(1024 * (i + 4) for i in range(8)))


if __name__ == "__main__":
    seeded()
    identities()
    overlap()
    large()
    print("All formula checks passed.")
