"""Independent evaluation of tiny products and exact large-product identities."""

import sys
from itertools import product
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def evaluate(expr, choice):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return choice[a][b]
    left = evaluate(a, choice)
    right = evaluate(b, choice)
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    assert op == "*"
    return left * right


def verify(tables, expr, expected):
    result = solve(tables, expr)
    assert type(result) is int and result == expected, (expr, result, expected)


def hand_checks():
    x, y, z = ("col", 0, 0), ("col", 0, 1), ("col", 1, 0)
    a = ((1, 4, 0, 1), (-2, 5, 0, 1), (1, 4, 0, 1))
    b = ((7, 0, 1, 2), (-3, 0, 0, 2))
    verify((a, ()), x, 0)
    verify(((), b), 17, 0)
    verify((a, b), -7, -42)
    verify((a, b), 0, 0)
    verify((a, b), ("*", x, x), 12)
    verify((a, b), ("*", x, y), -4)
    verify((a, b), ("+", x, z), 12)
    verify((a, b), ("-", ("*", x, z), ("*", z, x)), 0)
    verify((a, ((-3, 0, 0, 0),)), ("*", z, y), -39)

    # The last additive factor connects both formerly independent sources.
    first = ((1, 2, 0, 0), (3, 4, 0, 0))
    second = ((5, 7, 0, 0), (-1, 2, 0, 0))
    third = ((2, 0, 0, 0), (4, 0, 0, 0))
    bridge = ("*", ("*", x, z), ("-", y, ("col", 1, 1)))
    verify((first, second, third), ("*", bridge, ("col", 2, 0)), -456)
    single = ((-1, 1, 0, 0),)
    verify((single, single, b), ("*", x, z), 2)

    # The first table's two column sums agree despite different row values.
    # Its cancellation leaves a constant that still counts the second table.
    equal_sums = ((1, 0, 0, 0), (2, 3, 0, 0))
    cancel = ("*", ("-", x, y), ("*", z, z))
    verify((equal_sums, b * 128), ("+", cancel, 5), 5 * 2 * 256)
    verify((equal_sums, b * 128), cancel, 0)

    # A single source monomial with powers 3, 2, 1, 1.
    mixed = ("*", ("*", x, ("*", x, x)), ("*", y, y))
    mixed = ("*", mixed, ("*", ("col", 0, 2), ("col", 0, 3)))
    verify((((2, 3, -1, 0), (-1, 4, 5, 2)),), mixed, -160)

    # Exactly 127 syntax nodes. The exponent must not carry into table one.
    power = ("col", 0, 3)
    for _ in range(6):
        power = ("*", power, power)
    extreme = ((0, 0, 0, -1000000), (0, 0, 0, 2))
    verify((extreme, a), power, 3 * (1000000**64 + 2**64))


def large_products():
    # There are 2**80 choices. The product from seven sources is constant
    # and negative, and the eighth contributes its full multiplicity.
    rows = ((1000000, -1000000, 0, 0), (-1000000, 1000000, 0, 0)) * 512
    expr = 1
    for i in range(7):
        expr = ("*", expr, ("*", ("col", i, 0), ("col", i, 1)))
    verify((rows,) * 8, expr, -(10**84) * 2**80)

    # Eight two-term sums produce exactly 256 distributed terms.
    pair = ((0, 0, 1, 2), (0, 0, 3, -1)) * 128
    expr = 1
    for i in range(8):
        expr = ("*", expr, ("+", ("col", i, 2), ("col", i, 3)))
    verify((pair,) * 8, expr, (5 * 128)**8)

    # Force distribution inside an outer subtraction, also at the term cap.
    plus = minus = 1
    for i in range(7):
        a, b = ("col", i, 2), ("col", i, 3)
        plus = ("*", plus, ("+", a, b))
        minus = ("*", minus, ("-", a, b))
    verify((pair,) * 8, ("-", plus, minus), (640**7 - 384**7) * 256)


def tiny_expr(rng, sources, depth):
    if depth == 0 or rng.randrange(8) == 0:
        if rng.randrange(4) == 0:
            return rng.choice((-1000000, -2, -1, 0, 1, 2, 1000000))
        return "col", rng.randrange(sources), rng.randrange(4)
    op = rng.choice(("+", "-", "*", "*"))
    left = tiny_expr(rng, sources, depth - 1)
    right = left if rng.randrange(7) == 0 else tiny_expr(rng, sources, depth - 1)
    return op, left, right


def differential():
    for seed in range(256):
        rng = Random(seed)
        tables = []
        for i in range(rng.randint(1, 4)):
            rows = []
            for _ in range(rng.randint(1, 4)):
                x = rng.randint(-6, 6)
                row = (x, -x, x + rng.randint(-2, 2), rng.choice((-1000000, 0, 3, 1000000)))
                rows.append(rows[0] if rows and rng.randrange(4) == 0 else row)
            tables.append(() if i == 0 and seed % 19 == 0 else tuple(rows))
        tables = tuple(tables)
        # Four binary levels bound distributed term counts by 256.
        expr = tiny_expr(rng, len(tables), 4)
        expected = sum(evaluate(expr, choice) for choice in product(*tables))
        verify(tables, expr, expected)


def crossed_products():
    # Begin with disjoint factors. Subsequent factors connect previously
    # separate tables through other columns, in different orders.
    for seed in range(256, 320):
        rng = Random(seed)
        tables = tuple(
            tuple(tuple(rng.randint(-5, 5) for _ in range(4)) for _ in range(3))
            for _ in range(4)
        )
        expr = -3
        for i in range(4):
            expr = ("*", expr, ("+", ("col", i, 0), ("col", i, 1)))
        links = ((0, 2), (1, 3), (2, 1), (3, 0))
        for i, j in rng.sample(links, seed % 5):
            expr = ("*", expr, ("-", ("col", i, 2), ("col", j, 3)))
        expected = sum(evaluate(expr, choice) for choice in product(*tables))
        verify(tables, expr, expected)


if __name__ == "__main__":
    hand_checks()
    large_products()
    differential()
    crossed_products()
    print("Hand identities, large products and 320 seeded comparisons passed")
