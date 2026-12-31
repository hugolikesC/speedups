"""Check the algebra against literal enumeration of small independent tables."""

import os
import sys
from itertools import product
from random import Random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from candidate import solve


def value(expr, selected):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return selected[a][b]
    x, y = value(a, selected), value(b, selected)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def compare(tables, expr, label):
    expected = sum(value(expr, rows) for rows in product(*tables))
    actual = solve(tables, expr)
    assert type(actual) is int and actual == expected, (label, tables, expr, actual, expected)


def examples():
    a = ((2, -2, 3, -1), (-2, 2, -3, 4))
    b = ((5, 2, 2, 1), (2, -1, 3, 0), (-1, 1, 0, 0))
    unused = ((1, 2, 3, 4),) * 4
    tables = a, b, unused
    x, y, z = ("col", 0, 0), ("col", 0, 1), ("col", 1, 0)
    assert solve(tables, 7) == 168
    assert solve(tables, ("-", 3, ("*", 2, 5))) == -168
    assert solve(tables, z) == 48
    assert solve(tables, ("*", x, y)) == -96
    assert solve(tables, ("*", x, x)) == 96
    assert solve(tables, ("-", ("*", x, y), ("*", y, x))) == 0
    assert solve(tables, ("*", ("+", x, z), ("+", y, z))) == 144
    assert solve((a, ()), 7) == 0
    assert solve((a, ()), x) == 0
    assert solve(((), b), ("*", x, z)) == 0
    assert solve((a,), x) == 0
    assert solve((b,), x) == 6
    assert solve((a,), x) == 0

    # The left product can eliminate table zero while retaining table one.
    inner = ("*", ("+", x, z), ("-", y, z))
    compare(tables, ("*", inner, ("+", z, ("col", 2, 0))), "partial reduction")
    compare(tables, ("*", ("+", inner, ("*", 2, x)), ("-", x, z)), "overlap")
    high = ("+", x, z)
    for _ in range(3):
        high = ("*", high, high)
    compare(tables, high, "256 distributed terms")

    local = x
    for k in (2, 3, 0, 1, 2, 3):
        local = ("*", local, ("col", 0, k))
        compare(tables, local, "mixed powers")
    power = x
    for _ in range(6):
        power = ("*", power, power)
    assert solve((a,), power) == 2 * 2**64

    # All physical rows count, including duplicates and unreferenced tables.
    rows = ((-1_000_000, 0, 0, 0),) * 4096
    many = (rows,) * 8
    assert solve(many, -1) == -(4096**8)
    term = x
    for i in range(1, 8):
        term = ("*", term, ("col", i, 0))
    assert solve(many, term) == (-1_000_000 * 4096) ** 8
    assert solve(many, power) == 4096**8 * 1_000_000**64

    # Eight independent two-term factors imply 256 distributed terms.
    factors = tuple(("+", ("col", i, 0), ("col", i, 1)) for i in range(8))
    expr = factors[0]
    for factor in factors[1:]:
        expr = ("*", expr, factor)
    assert solve((b * 128,) * 8, expr) == (8 * 128) ** 8


def draw(rng, count, depth):
    if not depth or rng.randrange(5) == 0:
        if rng.randrange(5) == 0:
            return rng.randint(-4, 4), 1
        return ("col", rng.randrange(count), rng.randrange(4)), 1
    a, na = draw(rng, count, depth - 1)
    b, nb = (a, na) if rng.randrange(8) == 0 else draw(rng, count, depth - 1)
    op = rng.choice(("+", "-", "*", "*"))
    return (op, a, b), na * nb if op == "*" else na + nb


def random_checks():
    for seed in range(384):
        rng = Random(seed)
        count = rng.randint(1, 5)
        tables = tuple(
            tuple(tuple(rng.randint(-5, 5) for _ in range(4)) for _ in range(rng.randint(1, 3)))
            for _ in range(count)
        )
        while True:
            expr, terms = draw(rng, count, rng.randint(2, 6))
            if terms <= 256:
                break
        compare(tables, expr, seed)

    # Every source here has several physical rows. The shared table changes
    # between levels, so the inner result must retain exactly the needed fields.
    for seed in range(128):
        rng = Random(seed + 1000)
        tables = tuple(
            tuple(tuple(rng.randrange(-4, 5) for _ in range(4)) for _ in range(2))
            for _ in range(4)
        )
        def col(i):
            return "col", i, rng.randrange(4)

        a = ("+", ("*", col(0), col(1)), col(2))
        b = ("-", ("+", col(0), col(2)), rng.randrange(-3, 4))
        c = ("+", ("*", col(1), col(3)), col(2))
        bridge = ("*", a, b)
        expr = ("*", ("-", bridge, c), ("+", c, col(3)))
        compare(tables, expr, ("overlapping tables", seed))


if __name__ == "__main__":
    examples()
    random_checks()
    print("Hand checks and 512 seeded comparisons passed")
