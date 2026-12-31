"""Independent enumeration on small inputs and closed forms for huge totals."""

import os
import sys
from itertools import product
from random import Random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from candidate import solve


def value(expr, chosen):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return chosen[a][b]
    x, y = value(a, chosen), value(b, chosen)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def expect(tables, expr, answer):
    result = solve(tables, expr)
    assert type(result) is int and result == answer, (tables, expr, result, answer)


def examples():
    a = ((2, 3, 10, -2), (2, 3, 10, -2), (-4, 5, -6, 1))
    b = ((-2, 9, 2, 2), (2, -1, 0, 0))
    c = ((1, 3, 4, 5),) * 4
    x, y = ("col", 0, 0), ("col", 0, 1)
    z, w = ("col", 1, 0), ("col", 1, 1)
    h = ("col", 2, 0)

    expect((a, (), c), 41, 0)
    expect(((), b), x, 0)
    expect((a, b, c), -11, -264)
    expect((a, b, c), ("*", -3, ("+", 2, 4)), -432)
    expect((a,), ("*", x, y), -8)
    expect((a,), ("*", x, x), 24)
    expect((a,), ("*", ("+", x, 2), ("-", x, 2)), 12)
    expect((a, b, c), ("+", y, w), 184)
    expect((a, b, c), ("*", ("+", x, z), ("-", x, z)), 96)
    expect((a, b, c), ("*", ("+", x, z), ("-", y, z)), -160)
    expect((a, b, c), ("*", ("+", x, z), ("-", y, h)), -64)
    expect((a, b[:1], c), ("*", y, z), -88)
    expect((a, b, c), ("+", ("-", x, x), h), 24)
    expect((a, b, c), ("*", 0, ("+", z, y)), 0)
    expect((a, b, c), ("+", ("*", x, y), ("*", y, x)), -128)
    expect((a, b, c), ("-", ("*", 5, ("+", x, 7)), y), 752)
    f, g = ("+", x, z), ("-", y, w)
    expect((a, b, c), ("-", ("*", f, g), ("*", g, f)), 0)
    expect((a, b, c), ("*", x, ("+", z, h)), 0)
    # An all-additive path at the depth limit still counts absent inputs.
    deep = y
    for _ in range(31):
        deep = ("+", deep, w)
    expect((a, b, c), deep, 4 * (11 * 2 + 31 * 8 * 3))


def huge():
    m = 1_000_000
    rows = ((m, -m, 3, 7), (-m, m, 3, 7)) * 256
    tables = (rows,) * 8
    choices = 512 ** 8
    expect(tables, 1, choices)

    # At each table the joint product of the first two columns is constant.
    expr = 1
    for i in range(8):
        pair = ("*", ("col", i, 0), ("col", i, 1))
        expr = ("*", expr, ("+", pair, 1))
    expect(tables, expr, choices * (1 - m * m) ** 8)

    # Exactly half the choices give equal signs, and six tables are unused.
    power = ("+", ("col", 0, 0), ("col", 1, 0))
    for _ in range(3):
        power = ("*", power, power)
    expect(tables, power, (choices // 2) * (2 * m) ** 8)

    # Interleaving the four pairs of tables should not couple their choices.
    pairs = tuple(
        ("+", ("col", i, 0), ("col", i + 1, 0)) for i in range(0, 8, 2)
    )
    expr = 1
    for pair in pairs + pairs:
        expr = ("*", expr, pair)
    expect(tables, expr, choices * (2 * m * m) ** 4)

    # Sixty-four leaves plus sixty-three internal products.
    power = ("col", 0, 0)
    for _ in range(6):
        power = ("*", power, power)
    expect(tables, power, choices * m ** 64)


def sample(seed):
    rng = Random(seed)
    n = rng.randint(1, 5)
    tables = tuple(
        tuple(tuple(rng.randint(-5, 5) for _ in range(4)) for _ in range(rng.randint(1, 3)))
        for _ in range(n)
    )

    def draw(depth, budget):
        if not depth or rng.randrange(7) == 0:
            if rng.randrange(5) == 0:
                return rng.randint(-4, 4)
            return "col", rng.randrange(n), rng.randrange(4)
        op = "*" if budget == 1 else rng.choice(("+", "-", "*", "*"))
        if op == "*":
            first = rng.randint(1, min(16, budget))
            second = budget // first
        else:
            first = rng.randrange(1, budget)
            second = budget - first
        left = draw(depth - 1, first)
        right = draw(depth - 1, second)
        return op, left, right

    return tables, draw(rng.randint(2, 6), 256)


def ring(seed):
    # Every table is shared by two factors, in an arbitrary product order.
    rng = Random(seed)
    tables = tuple(
        tuple(tuple(rng.randint(-4, 4) for _ in range(4)) for _ in range(2))
        for _ in range(8)
    )
    expr = 1
    for i in rng.sample(range(8), 8):
        x = ("col", i, rng.randrange(4))
        y = ("col", (i + 1) % 8, rng.randrange(4))
        expr = ("*", expr, (rng.choice(("+", "-")), x, y))
    return tables, expr


if __name__ == "__main__":
    examples()
    huge()
    for generator, count in ((sample, 400), (ring, 24)):
        for seed in range(count):
            tables, expr = generator(seed)
            expect(tables, expr, sum(value(expr, rows) for rows in product(*tables)))
    print("Hand checks, large products and 424 seeded comparisons passed")
