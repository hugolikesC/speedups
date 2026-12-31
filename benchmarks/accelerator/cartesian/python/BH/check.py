"""Deterministic checks against recursive evaluation on physical row choices."""

from itertools import product
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import candidate


M = 1_000_000


def evaluate(expr, choice):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return choice[a][b]
    x = evaluate(a, choice)
    y = evaluate(b, choice)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def shape(expr):
    if type(expr) is int or expr[0] == "col":
        return 1, 1, 1
    op, a, b = expr
    na, da, ta = shape(a)
    nb, db, tb = shape(b)
    return 1 + na + nb, 1 + max(da, db), ta * tb if op == "*" else ta + tb


def verify(tables, expr, expected=None):
    nodes, depth, terms = shape(expr)
    assert nodes <= 127 and depth <= 32 and terms <= 256
    if expected is None:
        expected = sum(evaluate(expr, choice) for choice in product(*tables))
    actual = candidate.solve(tables, expr)
    assert type(actual) is int and actual == expected, (expr, actual, expected)


def multiply(factors):
    value, *rest = factors
    for arg in rest:
        value = ("*", value, arg)
    return value


def hand():
    x, y, z, w = (("col", 0, i) for i in range(4))
    rows = ((2, 3, -M, M), (4, -1, 2, 7), (2, 3, -M, M))
    unused = ((-4, 5, 0, 0),) * 7
    verify((rows,), x, 8)
    verify((rows,), ("*", x, x), 24)
    verify((rows,), ("*", x, y), 8)
    verify((rows, unused), ("-", ("*", x, y), ("*", x, x)), -112)
    verify((rows, unused), ("+", ("*", x, y), 2), 98)
    verify((rows, unused), -7, -147)
    verify((rows, unused), 0, 0)
    verify((rows, ()), x, 0)
    verify(((), rows), -5, 0)
    verify((rows,), multiply((z, y, w, w, z, w, x, x, z)))
    verify((rows,), ("-", ("*", x, y), ("*", y, x)), 0)
    verify((rows, unused), ("+", ("*", x, ("col", 1, 0)), ("col", 1, 1)))
    verify((rows[:1], rows), ("-", ("*", x, ("col", 1, 3)), y))
    verify((rows[:1],), ("*", ("+", x, y), ("-", z, w)), -10 * M)

    term = x
    for _ in range(31):
        term = ("-", term, 1)
    verify((rows,), term, 8 - 31 * 3)

    # A monomial with 64 identical leaves in the highest packed field.
    term = ("col", 7, 3)
    for _ in range(6):
        term = ("*", term, term)
    verify((unused,) * 7 + (rows,), term, 7**7 * (2 * M**64 + 7**64))
    assert candidate._dot((M**11, -M), (M**5, M**15)) == 0


def huge_product():
    rows = ((M, -M, 5, 0), (-M, M, 7, 0)) * 1024
    tables = (rows,) * 8
    # Every pair contributes -M squared, irrespective of the chosen row.
    pairs = tuple(("*", ("col", i, 0), ("col", i, 1)) for i in range(8))
    verify(tables, ("-", multiply(pairs), 7), (M**16 - 7) * 2048**8)
    # Exactly 256 distributed terms. Each table contributes 1024 * (5 + 7).
    factors = tuple(("+", ("col", i, 0), ("col", i, 2)) for i in range(8))
    verify(tables, multiply(factors), (12 * 1024)**8)
    verify(tables, ("*", ("col", 0, 0), ("col", 7, 2)), 0)
    verify(tables, ("col", 4, 2), 12 * 1024 * 2048**7)


def dense():
    # Four choices of exponent per field give 256 distinct monomials.
    rows = ((M, -M, 8, -3), (5, -1, 0, 7), (9, 4, -6, 2))
    columns = tuple(("col", 1, k) for k in range(4))
    factors = tuple(f for c in columns for f in (("+", 1, c), ("+", 1, ("*", c, c))))
    expr = multiply(factors)
    assert shape(expr) == (39, 10, 256)
    verify((rows[:2], rows), expr)
    verify((rows[:2], rows), ("*", -5, expr))
    # After cancellation the second source vanishes from the polynomial,
    # but an evaluation of the original formula still sees it.
    other = ("col", 0, 3)
    reduced = multiply(factors[:-1])
    verify((rows[:2], rows), ("-", 7, reduced))
    verify((rows[:2], rows), ("+", ("-", other, other), reduced))


def seeded():
    for seed in range(320):
        rng = Random(seed)
        size = rng.randrange(1, 6)
        numbers = (-M, -7, -1, 0, 1, 2, 5, M)

        def table():
            rows = tuple(tuple(rng.choice(numbers) for _ in range(4))
                         for _ in range(rng.randrange(1, 4)))
            if len(rows) > 1 and rng.randrange(4) == 0:
                return rows[:-1] + rows[:1]
            return rows

        def expression(leaves):
            if leaves == 1:
                if rng.randrange(5) == 0:
                    return rng.choice(numbers)
                return "col", rng.randrange(size), rng.randrange(4)
            split = rng.randrange(1, leaves)
            op = rng.choice(("+", "-", "*", "*"))
            return op, expression(split), expression(leaves - split)

        tables = tuple(table() for _ in range(size))
        expr = expression(rng.randrange(1, 16))
        try:
            verify(tables, expr)
        except AssertionError as exc:
            raise AssertionError(f"seed {seed}") from exc


if __name__ == "__main__":
    hand()
    huge_product()
    dense()
    seeded()
    print("Hand cases, large products and 320 seeded exhaustive comparisons passed")
