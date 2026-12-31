"""Compare tiny batches to an independent exhaustive expression interpreter."""

import sys
from itertools import product
from math import prod
from operator import add, mul, sub
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
import candidate
from candidate import solve


def oracle(tables, expr):
    ops = {"+": add, "-": sub, "*": mul}

    def value(node, rows):
        if type(node) is int:
            return node
        op, a, b = node
        if op == "col":
            return rows[a][b]
        return ops[op](value(a, rows), value(b, rows))

    return sum(value(expr, rows) for rows in product(*tables))


def check(tables, expr, expected=None):
    if expected is None:
        expected = oracle(tables, expr)
    result = solve(tables, expr)
    assert type(result) is int and result == expected, (expr, expected, result)


def square(expr):
    return "*", expr, expr


def hand_cases():
    x, y, z, w = (("col", 0, k) for k in range(4))
    a = ((2, 3, -2, 4), (-2, -3, 2, 5))
    b = ((-9, 0, 0, 1),) * 3
    check((a, ()), 11, 0)
    check(((), a), ("*", x, y), 0)
    check((a, b), -7, -42)
    check((a, b), w, 27)
    check((a, b), ("*", x, y), 36)
    check((a, b), ("*", x, ("col", 1, 0)), 0)
    check((a, b, b), ("*", w, ("col", 2, 0)), -729)
    check((a,), square(x), 8)
    check((a,), ("-", ("*", x, y), ("*", y, x)), 0)
    check((a,), square(("-", ("*", x, y), 6)), 0)
    check((a,), ("*", ("*", x, y), ("*", z, w)), 12)
    check((a,), ("*", square(x), ("*", square(y), ("*", z, w))), 72)
    check((a, b), ("*", ("+", w, 1), ("-", ("col", 1, 0), 2)), -363)
    check((a[:1], b[:1]), ("-", square(z), ("*", y, ("col", 1, 0))), 31)

    # Four choices in each of four factors give exactly 256 expanded terms.
    blend = ("+", ("+", x, y), ("+", z, w))
    check((a,), square(square(blend)), 7**4 + 2**4)
    check((b, a), ("*", ("+", ("col", 1, 0), 5), ("-", 8, ("col", 1, 1))), 204)
    mixed = ("+", ("+", x, y), ("+", ("col", 1, 3), ("col", 1, 0)))
    check((a, b), square(square(mixed)), 3 * ((5 - 8)**4 + (-5 - 8)**4))
    chain = x
    for _ in range(31):
        chain = ("*", chain, y)
    check((a,), chain, 4 * 3**31)

    # The highest field can occur in all 64 leaves of a 127-node expression.
    high = ("col", 7, 3)
    for _ in range(6):
        high = square(high)
    extreme = ((0, 0, 0, -1_000_000), (0, 0, 0, 1_000_000))
    check((a,) * 7 + (extreme,), high, 2**8 * 1_000_000**64)
    wide = ((1_000_000, -1_000_000, 3, 0),) * 3
    check((wide,), ("*", square(square(x)), square(y)), 3 * 10**36)

    # Independent sums remain factored even when there are 2**80 choices.
    large = tuple(((i - 3, 10, 0, 1),) * 1024 for i in range(8))
    factors = tuple(("-", ("col", i, 0), ("col", i, 1)) for i in range(8))
    expr = factors[0]
    for factor in factors[1:]:
        expr = ("*", expr, factor)
    check(large, expr, 1024**8 * prod(i - 13 for i in range(8)))
    check(large, square(("-", x, ("col", 7, 0))), 49 * 1024**8)


def random_expr(rng, width, depth):
    if depth == 0 or rng.randrange(6) == 0:
        if rng.randrange(4) == 0:
            return rng.choice((-1_000_000, -5, -1, 0, 1, 7, 1_000_000)), 1
        return ("col", rng.randrange(width), rng.randrange(4)), 1
    left, m = random_expr(rng, width, depth - 1)
    if rng.randrange(5) == 0:
        right, n = left, m
    else:
        right, n = random_expr(rng, width, depth - 1)
    op = rng.choice(("+", "-", "*", "*"))
    size = m * n if op == "*" else m + n
    return ((op, left, right), size) if size <= 256 else (left, m)


def seeded():
    for seed in range(384):
        rng = Random(seed)
        width = rng.randint(1, 5)
        tables = []
        for i in range(width):
            rows = []
            for _ in range(rng.randint(1, 3)):
                x, y = rng.randint(-6, 6), rng.randint(-6, 6)
                rows.append((x, y, x * y, x - y))
            if seed % 7 == 0:
                rows[-1] = rows[0]
            if seed % 29 == 0 and i == 0:
                rows.clear()
            tables.append(tuple(rows))
        expr, _ = random_expr(rng, width, 5)
        check(tuple(tables), expr)


if __name__ == "__main__":
    hand_cases()
    seeded()
    # Exercise the older interpreter's exact dot product on newer builds too.
    original = candidate.sumprod
    if original is not candidate._portable_dot:
        try:
            candidate.sumprod = candidate._portable_dot
            hand_cases()
            seeded()
        finally:
            candidate.sumprod = original
    print("Hand checks and 384 seeded comparisons passed for each available path")
