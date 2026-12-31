"""Compare exact sums with enumeration only for small products."""

from itertools import product
from math import prod
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def evaluate(rows, expr):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    x, y = evaluate(rows, a), evaluate(rows, b)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    return x * y


def compare(tables, expr):
    assert prod(map(len, tables)) < 1000
    expected = sum(evaluate(rows, expr) for rows in product(*tables))
    result = solve(tables, expr)
    assert type(result) is int and result == expected, (expr, result, expected)


def col(t, k):
    return "col", t, k


def seeded():
    for seed in range(256):
        rng = Random(seed)
        n = rng.randrange(1, 5)
        tables = tuple(
            tuple(tuple(rng.randrange(-5, 6) for _ in range(4))
                  for _ in range(rng.randrange(1, 5)))
            for _ in range(n)
        )
        if seed % 17 == 0:
            tables = tables[:-1] + ((),)

        # Four binary levels give at most 16 leaves and 256 expanded terms.
        def draw(depth):
            if not depth or rng.randrange(7) == 0:
                if rng.randrange(5) == 0:
                    return rng.randrange(-3, 4)
                return col(rng.randrange(n), rng.randrange(4))
            left = draw(depth - 1)
            right = left if rng.randrange(7) == 0 else draw(depth - 1)
            return rng.choice(("+", "-", "*", "*")), left, right

        compare(tables, draw(4))


def projections():
    x, y, z, w = (col(0, i) for i in range(4))
    a, b = col(1, 0), col(1, 2)
    for seed in range(24):
        rng = Random(500 + seed)
        pool = tuple(tuple(rng.randrange(-9, 10) for _ in range(4)) for _ in range(6))
        repeated = tuple(rng.choice(pool) for _ in range(129))
        other = ((1, 0, 3, 4), (-2, 1, 5, 0), (0, 1, -4, 3))
        compare((repeated, other), ("*", ("+", x, a), ("*", y, ("-", z, w))))
        compare((repeated, other), ("*", ("-", a, x), ("*", ("+", w, b), ("*", y, z))))
        noisy = tuple((u, i, v, t) for i, (u, _, v, t) in enumerate(repeated))
        compare((noisy, other), ("+", y, ("*", z, ("*", z, a))))
        compare((noisy,), ("*", x, ("-", z, w)))
        compare((noisy,), ("*", y, ("-", z, w)))

    # The end samples repeat but the middle is mostly unique.
    border = ((-1, 0, 1, 2),) * 16
    center = tuple((i, 0, 1, 2) for i in range(96))
    compare((border + center + border,), ("*", x, x))
    for size in (63, 64, 65):
        rows = tuple((i % 3 - 1, i, 2 - i % 5, i % 2) for i in range(size))
        # The linear x sum can share the projection. The unique y stays out.
        compare((rows,), ("+", ("*", x, x), ("-", x, y)))
        compare((rows,), ("+", ("*", x, z), ("-", x, z)))


def hand_checks():
    x, y, z = col(0, 0), col(0, 1), col(1, 1)
    rows = ((-2, 2, 1, 0), (2, -2, 0, 1))
    extra = ((1, 3, 2, 0),) * 3
    assert solve((rows, extra), ("*", x, y)) == -24
    assert solve((rows, extra), ("*", x, x)) == 24
    assert solve((rows, extra), ("+", ("-", x, x), z)) == 18
    assert solve((rows, extra), ("-", ("*", z, x), ("*", x, z))) == 0
    assert solve((rows, extra), ("-", 4, z)) == 6
    assert solve((rows, extra), -7) == -42
    assert solve((rows, (), extra), x) == 0
    assert solve(((),), 91) == 0
    assert solve((rows,), ("+", x, y)) == 0
    assert solve((((5, -1, 4, -8),), extra), ("*", x, z)) == 45

    # The highest packed field can have exponent 64. Never enumerate this product.
    many = ((1, 2, 3, -1_000_000),) * 2048
    expr = col(7, 3)
    for _ in range(6):
        expr = ("*", expr, expr)
    assert solve((many,) * 8, expr) == 2048**8 * 1_000_000**64

    # Eight independent sums would produce 256 terms if fully distributed.
    expr = ("+", col(0, 0), col(0, 2))
    for t in range(1, 8):
        expr = ("*", expr, ("+", col(t, 0), col(t, 2)))
    assert solve((many,) * 8, expr) == (2048 * 4)**8

    # Both tables stay open across all eight factors, testing a different plan.
    expr = 1
    for i in range(8):
        expr = ("*", expr, ("+", col(0, i % 4), col(1, (3 - i) % 4)))
    compare((rows, extra), expr)
    deep = x
    for i in range(31):
        deep = ("-", deep, col(i % 2, i % 4))
    compare((rows, extra), deep)


if __name__ == "__main__":
    hand_checks()
    seeded()
    projections()
    print("Passed hand checks and 385 comparisons with enumeration")
