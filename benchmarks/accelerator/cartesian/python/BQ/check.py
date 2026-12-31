"""Compare the solver with direct arithmetic on small Cartesian products."""

import sys
from itertools import product
from pathlib import Path
from random import Random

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
    return x * y


def limits(expr):
    if type(expr) is int or expr[0] == "col":
        return 1, 1, 1
    op, x, y = expr
    nx, dx, tx = limits(x)
    ny, dy, ty = limits(y)
    return 1 + nx + ny, 1 + max(dx, dy), tx * ty if op == "*" else tx + ty


def compare(tables, expr, expected=None):
    nodes, depth, terms = limits(expr)
    assert nodes <= 127 and depth <= 32 and terms <= 256
    actual = solve(tables, expr)
    direct = sum(evaluate(expr, rows) for rows in product(*tables))
    assert type(actual) is int and actual == direct, (tables, expr, actual, direct)
    if expected is not None:
        assert direct == expected


def square_power(expr, times):
    for _ in range(times):
        expr = ("*", expr, expr)
    return expr


def examples():
    a = ((1, 2, -1, 3), (3, -2, 2, 9), (1, 2, -1, 3))
    b = ((5, 0, 1, 2), (-5, 3, -2, 7))
    c = ((2, 7, 6, 5), (4, 3, 2, 1), (-2, 5, 8, 0))
    x, y, z, w = (("col", 0, k) for k in range(4))
    u, v = ("col", 1, 0), ("col", 2, 1)

    compare((a, b), -7, -42)
    compare((a, (), c), 13, 0)
    compare(((),), x, 0)
    compare((a, b), ("*", x, y), -4)
    compare((a, b), ("*", x, x), 22)
    compare((a, b), ("*", ("-", x, y), ("+", x, y)), -2)
    compare((a, b, c), ("*", ("+", x, u), ("-", y, v)))
    compare((a, b, c), ("*", u, ("+", x, v)), 0)
    compare((a, b, c), ("-", ("*", x, u), ("*", u, x)), 0)
    compare((a, b[:1], c), ("*", ("-", u, 5), ("+", x, v)), 0)
    compare((a, b[:1], c[:1]), ("+", ("*", v, u), x), 110)
    mixed = ("*", ("*", x, square_power(y, 2)), ("*", z, square_power(w, 1)))
    compare((a, b), mixed)
    cross = ("*", ("+", ("*", x, u), ("-", y, v)), ("-", ("*", y, u), w))
    compare((a, b, c), ("*", cross, ("+", ("*", v, z), ("-", v, u))))

    deep = x
    for _ in range(31):
        deep = ("+", deep, 1)
    compare((a, b), deep, 196)

    # Both expressions have 256 distributed terms. One repeats a sum,
    # the other connects every table to its two neighbors.
    compare((a, b), square_power(("+", x, y), 3), 2 * (2 * 3**8 + 1))
    # A local product in the last source mixes constants, powers and signs.
    p, q, r, s = (("col", 7, k) for k in range(4))
    base = ("-", ("*", -3, p), ("+", q, 2))
    local = ("*", square_power(base, 2), ("+", square_power(r, 1), s))
    compare((a[:1],) * 7 + (c,), local)
    shorter = square_power(base, 2)
    compare((a[:1],) * 7 + (c,), ("+", shorter, ("-", shorter, 7)))
    ring = 1
    for i in range(8):
        ring = ("*", ring, ("+", ("col", i, 0), ("col", (i + 1) % 8, 1)))
    compare((b,) * 8, ring)

    # Exactly 127 nodes, with the highest possible exponent in the last field.
    large = ((0, 0, 0, 10**6), (0, 0, 0, -(10**6)), (0, 0, 0, -2))
    power = square_power(("col", 7, 3), 6)
    compare((b,) * 7 + (large,), power, 2**7 * (2 * 10**384 + 2**64))

    # Each table has 1,024 physical choices. The independent sums give
    # 256 distributed terms but can be multiplied directly by hand.
    source = ((2, -1, 0, 0), (1, 4, 0, 0)) * 512
    tables = (source,) * 8
    expr = 1
    for i in range(8):
        expr = ("*", expr, ("+", ("col", i, 0), ("col", i, 1)))
    assert solve(tables, expr) == 3072**8
    assert solve(tables, -9) == -9 * 1024**8
    assert solve(tables, ("*", x, y)) == 1024**8


def random_expr(rng, width, depth):
    if not depth or rng.randrange(6) == 0:
        if rng.randrange(4) == 0:
            return rng.randint(-3, 3), 1
        return ("col", rng.randrange(width), rng.randrange(4)), 1
    a, terms_a = random_expr(rng, width, depth - 1)
    if rng.randrange(5) == 0:
        b, terms_b = a, terms_a
    else:
        b, terms_b = random_expr(rng, width, depth - 1)
    op = rng.choice(("+", "-", "*", "*"))
    size = terms_a * terms_b if op == "*" else terms_a + terms_b
    if size > 256:
        return a, terms_a
    return (op, a, b), size


def differential():
    for seed in range(384):
        rng = Random(seed)
        width = rng.randint(1, 4)
        tables = tuple(
            tuple(tuple(rng.randint(-6, 6) for _ in range(4))
                  for _ in range(rng.randint(1, 3)))
            for _ in range(width)
        )
        expr, _ = random_expr(rng, width, 5)
        compare(tables, expr)
        if seed % 19 == 0:
            compare(tables[:-1] + ((),), expr, 0)


if __name__ == "__main__":
    examples()
    differential()
    print("Hand cases and 384 seeded differential cases passed.")
