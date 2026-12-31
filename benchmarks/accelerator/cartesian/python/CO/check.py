"""Exact checks by direct evaluation over small Cartesian products."""

from itertools import product
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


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
    assert op == "*"
    return x * y


def check(tables, expr, expected=None):
    if expected is None:
        expected = sum(evaluate(expr, rows) for rows in product(*tables))
    result = solve(tables, expr)
    assert type(result) is int and result == expected, (tables, expr, result, expected)


def col(i, k=0):
    return ("col", i, k)


def hand_checks():
    a = ((2, -2, 0, 1), (-3, 3, 1, 2), (2, -2, 0, 1))
    b = ((1, 5, 2, 0), (-1, 4, 1, 0))
    c = ((3, 1, 0, 0),) * 4
    x, y, z = col(0), col(0, 1), col(1)
    tables = (a, b, c)
    check(tables, -7, -168)
    check(tables, ("*", x, y), -136)
    check(tables, ("*", x, x), 136)
    check(tables, ("*", ("+", x, z), ("-", x, z)), 112)
    check(tables, ("+", ("*", 0, x), col(1, 1)), 108)
    check(tables, ("-", ("*", y, z), ("*", z, y)), 0)
    check(tables, ("*", ("+", x, z), ("-", x, col(2))))
    check(tables, ("*", ("+", x, col(1, 1)), ("+", y, col(2))))
    # Both factors lose a shared table when the other two sums cancel.
    canceled = ("*", ("+", ("*", x, z), 1), ("+", ("*", x, col(2)), 1))
    check((a, b, b), canceled, 12)
    check((a, (), c), x, 0)
    check(((),), -2, 0)
    check((a,), ("-", 0, x), -1)

    # Maximal node count with one repeated field and signed inputs.
    power = x
    for _ in range(6):
        power = ("*", power, power)
    check((a,), power, 2 * 2**64 + 3**64)
    deep = x
    for _ in range(31):
        deep = ("-", 1, deep)
    check((a,), deep, 2)

    # Only z is shared at the root. Both x and z repeat inside the power.
    mixed = ("+", x, z)
    for _ in range(3):
        mixed = ("*", mixed, mixed)
    check((a, b), ("*", mixed, z), -52_160)

    # Eight two-term factors on a ring use all 256 distributed terms.
    ring = None
    for i in range(8):
        factor = ("+", col(i), col((i + 1) % 8, 1))
        ring = factor if ring is None else ("*", ring, factor)
    check((b,) * 8, ring)

    # Never enumerate these products. Every row in a table is identical.
    repeated = ((1_000_000, -1_000_000, 7, 0),) * 1024
    wide = col(0, 1)
    for i in range(1, 8):
        wide = ("*", wide, col(i))
    check((repeated,) * 8, wide, -(1024 * 1_000_000)**8)
    check((repeated,) * 8, -1, -(1024**8))
    check((a[:1] * 65_536,), x, 131_072)

    # One expression, two different inputs, then the first input again.
    quadratic = ("*", ("+", x, z), ("-", x, z))
    before = sys.getrefcount(tables) if hasattr(sys, "getrefcount") else None
    check(tables, quadratic, 112)
    check((b, a, c), quadratic, -112)
    check(tables, quadratic, 112)
    if before is not None:
        assert sys.getrefcount(tables) == before


def draw_expr(rng, count, depth):
    if depth == 0 or rng.randrange(9) == 0:
        if rng.randrange(5) == 0:
            return rng.randrange(-3, 4)
        return col(rng.randrange(count), rng.randrange(4))
    op = rng.choice(("+", "-", "*", "*"))
    return op, draw_expr(rng, count, depth - 1), draw_expr(rng, count, depth - 1)


def seeded_checks():
    for seed in range(400):
        rng = Random(seed)
        count = rng.randrange(1, 6)
        tables = tuple(
            tuple(tuple(rng.randrange(-5, 6) for _ in range(4))
                  for _ in range(rng.randrange(1, 4)))
            for _ in range(count)
        )
        # Four binary levels produce at most 256 terms before simplification.
        expr = draw_expr(rng, count, 4)
        check(tables, expr)


def coupled_checks():
    # Eight mixed binomials. Vary which axes must stay open at each product.
    for seed in range(400, 500):
        rng = Random(seed)
        count = rng.randrange(2, 6)
        tables = tuple(
            tuple(tuple(rng.randrange(-3, 4) for _ in range(4))
                  for _ in range(rng.randrange(1, 4)))
            for _ in range(count)
        )
        factors = []
        for _ in range(8):
            i, j = rng.sample(range(count), 2)
            left = ("*", col(i, rng.randrange(4)), col(i, rng.randrange(4)))
            right = ("*", col(j, rng.randrange(4)), col(rng.randrange(count)))
            factors.append((rng.choice(("+", "-")), left, right))
        while len(factors) > 1:
            rng.shuffle(factors)
            factors.append(("*", factors.pop(), factors.pop()))
        check(tables, factors[0])


if __name__ == "__main__":
    hand_checks()
    seeded_checks()
    coupled_checks()
    print("Hand checks and 500 seeded comparisons passed")
