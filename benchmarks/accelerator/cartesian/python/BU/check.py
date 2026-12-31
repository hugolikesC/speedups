"""Small independent Cartesian checks and exact results for large products."""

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
    x = evaluate(a, rows)
    y = evaluate(b, rows)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    return x * y


def check(tables, expr, expected=None):
    if expected is None:
        expected = sum(evaluate(expr, rows) for rows in product(*tables))
    answer = solve(tables, expr)
    assert type(answer) is int and answer == expected, (expr, answer, expected)


def square(expr, times):
    for _ in range(times):
        expr = ("*", expr, expr)
    return expr


def examples():
    a = ((1, 2, -3, 1), (-1, -2, 3, 0))
    b = ((1, 1, 0, 0), (2, -1, 0, 0), (2, -1, 0, 0))
    c = ((3, 2, 1, 0), (-3, 4, 5, 0))
    x, y, z, w = ("col", 0, 0), ("col", 0, 1), ("col", 1, 0), ("col", 2, 0)
    check((a, b), -7, -42)
    check((a, (), b), x, 0)
    check(((),), 9, 0)
    check((a,), ("*", x, y), 4)
    check((a, b), ("*", x, x), 6)
    check((a, b), ("*", x, z), 0)
    check((a, b), ("+", ("*", x, y), z), 22)
    check((a,), ("*", ("+", x, y), ("-", x, y)), -6)
    check((a, b, c), ("*", ("+", x, z), ("-", z, w)))
    check((a, b, c), ("*", ("*", ("+", x, z), ("-", x, w)), ("+", z, w)))
    check((a, b), ("*", ("-", ("+", x, z), ("+", z, x)), ("+", y, z)), 0)
    check((a, b, c), ("*", ("+", 7, ("*", z, x)), ("-", y, w)))
    check((a, b), square(("+", x, z), 3))  # 256 distributed terms
    check((a,), square(("+", x, y), 3))
    check((a, (b[0],)), ("*", ("+", x, z), ("-", y, z)))
    check(((a[0],), (b[0],)), ("+", ("*", y, z), x), 3)

    deep = x
    for _ in range(31):
        deep = ("-", 3, deep)
    check((a,), deep, 6)
    extreme = ((0, 0, 0, 1_000_000), (0, 0, 0, -1_000_000))
    check((a,) * 7 + (extreme,), square(("col", 7, 3), 6), 2**8 * 10**384)

    # The means of the two squares are 5 and 4. Six tables are unused.
    bulk = ((1, 2, 0, 0), (3, -2, 0, 0)) * 512
    other = ("col", 1, 1)
    check((bulk,) * 8, ("*", ("+", x, other), ("-", x, other)), 1024**8)
    check((bulk,) * 8, ("*", ("-", x, x), 9), 0)
    # All eight two-field sums are independent. Each one totals 2048.
    independent = ("+", x, y)
    for i in range(1, 8):
        independent = ("*", independent, ("+", ("col", i, 0), ("col", i, 1)))
    check((bulk,) * 8, independent, 2048**8)
    check((bulk,) * 8, ("*", x, other), 0)
    check((bulk,) * 8, ("*", x, ("col", 7, 0)), 4 * 1024**8)
    # Exercise signed cross terms, including a constant in the same square.
    check((a, b, c), square(("-", ("+", x, z), ("+", w, 5)), 1))


def random_expr(rng, columns, depth, terms):
    if depth == 0 or rng.randrange(5) == 0:
        return rng.choice(columns) if rng.randrange(4) else rng.randint(-3, 3)
    if terms == 1 or rng.randrange(2):
        op = "*"
        left = rng.randint(1, min(terms, 4))
        right = terms // left
    else:
        op = rng.choice(("+", "-"))
        left = rng.randrange(1, terms)
        right = terms - left
    return (op, random_expr(rng, columns, depth - 1, left),
            random_expr(rng, columns, depth - 1, right))


def randomized():
    for seed in range(512):
        rng = Random(seed)
        count = rng.randint(1, 5)
        tables = tuple(
            tuple(tuple(rng.randint(-3, 3) for _ in range(4))
                  for _ in range(rng.randint(1, 3)))
            for _ in range(count)
        )
        columns = [("col", i, j) for i in range(count) for j in range(4)]
        expr = random_expr(rng, columns, 5, rng.choice((4, 16, 64, 256)))
        check(tables, expr)


if __name__ == "__main__":
    examples()
    randomized()
