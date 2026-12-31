"""Differential checks and closed forms for products too large to enumerate."""

import random
import sys
from itertools import product
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def evaluate(expr, choice):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return choice[a][b]
    x, y = evaluate(a, choice), evaluate(b, choice)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    return x * y


def verify(tables, expr, expected=None):
    if expected is None:
        expected = sum(evaluate(expr, choice) for choice in product(*tables))
    answer = solve(tables, expr)
    assert type(answer) is int and answer == expected, (expr, answer, expected)


def tree(op, leaves):
    if len(leaves) == 1:
        return leaves[0]
    mid = len(leaves) // 2
    return op, tree(op, leaves[:mid]), tree(op, leaves[mid:])


def examples():
    x, y, z, w = (("col", 0, j) for j in range(4))
    rows = ((1, -1, 7, 0), (-1, 1, 7, 0), (2, -2, 7, 0), (-2, 2, 7, 0))
    verify((rows, ()), x, 0)
    verify(((),), -8, 0)
    verify((rows,), ("*", x, y), -10)
    verify((rows,), ("*", x, x), 10)
    verify((rows, rows), ("*", x, ("col", 1, 1)), 0)
    verify((rows, rows), ("*", x, y), -40)
    verify((rows, rows), ("-", ("*", x, y), ("*", y, x)), 0)
    verify((rows, rows[:1]), ("+", z, ("col", 1, 1)), 24)
    verify((rows,), ("-", w, 7), -28)

    # The same table object in eight independent positions, with signed inputs.
    wide = ((-1_000_000, 2, -7, -1_000_000), (1_000_000, 3, 5, 1_000_000)) * 32768
    verify((wide,) * 8, -11, -11 * 65536**8)
    top = tree("*", [("col", 7, 3)] * 64)
    verify((rows,) * 7 + (wide[:2],), top, 4**7 * 2 * 1_000_000**64)
    factors = [("+", 1, ("col", i, 1)) for i in range(8)]
    verify((wide,) * 8, tree("*", factors), (7 * 32768)**8)

    # All 256 monomials of degrees 0..3 per field across a chunk boundary.
    factors = []
    for field in (x, y, z, w):
        factors.extend((("+", 1, field), ("+", 1, ("*", field, field))))
    a, b = (2, -3, 4, 5), (6, 7, -2, 3)

    def all_powers(row):
        return prod((1 + v) * (1 + v * v) for v in row)

    long_rows = (a, b) * 1024 + (a,)
    verify((long_rows,) + (wide,) * 7, tree("*", factors),
           (1025 * all_powers(a) + 1024 * all_powers(b)) * 65536**7)

    # A requested power is also a prefix of longer products.
    high = tree("*", [x] * 42)
    verify((long_rows,), ("*", high, ("+", 1, ("*", y, ("+", x, z)))))

    # Two distinct tries in one call, with shared factors and constant terms.
    s, t, u = (("col", 1, j) for j in range(3))
    left = ("+", 3, ("*", x, ("-", y, z)))
    right = ("-", ("*", s, ("+", t, u)), 2)
    verify((long_rows[:17], rows * 5), ("*", left, right))
    verify((long_rows[:17], rows * 5), ("+", ("*", left, right), ("*", x, t)))


def differential():
    for seed in range(360):
        rng = random.Random(seed)
        count = rng.randint(1, 4)
        tables = []
        for i in range(count):
            size = rng.randint(16, 34) if i == 0 and seed % 3 == 0 else rng.randint(1, 3)
            rows = []
            for _ in range(size):
                if rows and rng.randrange(4) == 0:
                    rows.append(rng.choice(rows))
                else:
                    a, b, c = (rng.randint(-5, 5) for _ in range(3))
                    rows.append((a, b, c, a - b))
            tables.append(tuple(rows))

        def random_expr(depth):
            if depth and rng.randrange(6):
                return (rng.choice(("+", "-", "*", "*")),
                        random_expr(depth - 1), random_expr(depth - 1))
            if rng.randrange(4):
                return "col", rng.randrange(count), rng.randrange(4)
            return rng.randint(-4, 4)

        if seed % 3 == 0:
            # Force shared products on a table large enough to exercise the trie.
            common = ("col", 0, rng.randrange(4))
            terms = []
            for _ in range(6):
                fields = [("col", 0, rng.randrange(4)) for _ in range(rng.randint(1, 4))]
                terms.append(tree("*", fields + [random_expr(0)]))
            expr = ("*", common, tree("+", terms))
        else:
            # Four levels yield at most 256 distributed terms.
            expr = random_expr(4)
        verify(tuple(tables), expr)


if __name__ == "__main__":
    examples()
    differential()
    print("Hand checks and 360 seeded comparisons passed.")
