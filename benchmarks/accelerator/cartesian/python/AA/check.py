"""Independent evaluations and closed forms for Cartesian sums."""

import sys
from itertools import product
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, x, y = expr
    if op == "col":
        return rows[x][y]
    a = evaluate(x, rows)
    b = evaluate(y, rows)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    return a * b


def check(tables, expr, expected=None):
    if expected is None:
        expected = sum(evaluate(expr, rows) for rows in product(*tables))
    result = solve(tables, expr)
    assert type(result) is int and result == expected, (expr, result, expected)


def multiply(factors):
    if len(factors) == 1:
        return factors[0]
    mid = len(factors) // 2
    return "*", multiply(factors[:mid]), multiply(factors[mid:])


def hand_checks():
    left = ((2, 3, -7, 11), (-2, -3, 4, 8))
    right = ((5, 4, -2, 8), (-1, 6, 0, 2), (-1, 6, 0, 2))
    tables = left, right
    x, y, z = ("col", 0, 0), ("col", 0, 1), ("col", 1, 0)
    check(tables, -7, -42)
    check(tables, ("*", ("-", 7, 10), -3), 54)
    check(tables, z, 6)
    check(tables, ("*", x, y), 36)
    check(tables, ("*", x, x), 24)
    check(tables, ("*", ("+", x, y), ("-", x, z)), 60)
    independent = ("*", ("+", x, 1), ("-", z, 2))
    check(tables + (right,), independent, -18)
    check(tables, ("*", 3, ("*", independent, -2)), 36)
    check(tables, ("*", x, z), 0)
    check(tables, ("*", ("-", y, x), ("-", x, y)), -6)
    check(tables, ("*", ("+", x, x), ("-", z, z)), 0)
    diff = ("-", ("*", x, x), ("*", y, y))
    check(tables, ("-", ("*", ("+", x, y), ("-", x, y)), diff), 0)
    check((left, ()), x, 0)
    check(((), right), ("+", x, z), 0)
    check(((),), 99, 0)
    check((left[:1], right), ("*", ("+", x, y), z), 15)
    check((left[:1], right[:1]), ("*", ("+", x, y), z), 25)
    check((left,), multiply((("-", x, y),) * 8), 2)
    check((left,), multiply((("+", y, x),) * 8), 2 * 5**8)

    deep = x
    for _ in range(31):
        deep = ("+", 1, deep)
    check(tables, deep, 186)


def local_operations():
    tables = (((-2, 3, 5, -7), (4, -1, 3, 2), (4, -1, 3, 2)),)
    x, y, z, w = tuple(("col", 0, i) for i in range(4))
    factors = (x, y, ("+", x, y), ("-", y, x), ("+", w, z), ("-", z, w))
    for a, b in product(factors, repeat=2):
        check(tables, ("*", a, b))
    for n in (3, 4, 5, 17, 64):
        for width in range(1, 5):
            check(tables, multiply(tuple(("col", 0, i % width) for i in range(n))))
    check(tables, multiply(factors[2:] * 2))
    check(tables, multiply(tuple(("+", x, i) for i in range(1, 9))))

    # All eight factors share x, but the other fields are distinct. This
    # requires 256 distinct distributed terms in the general path.
    pairs = tuple((i, i + 1, -i, i - 2) for i in (2, -1))
    other = tuple(("col", i, 0) for i in range(1, 8)) + (("col", 1, 1),)
    check((pairs,) * 8, multiply(tuple(("+", x, col) for col in other)))


def seeded():
    for seed in range(320):
        rng = Random(seed)
        count = rng.randint(1, 4)
        tables = []
        for _ in range(count):
            rows = []
            for _ in range(rng.randint(1, 3)):
                if rows and rng.randrange(4) == 0:
                    rows.append(rows[0])
                else:
                    rows.append(tuple(rng.randint(-9, 9) for _ in range(4)))
            tables.append(tuple(rows))

        # Four binary levels have at most 256 distributed terms.
        def draw(depth):
            source = rng.randrange(count)
            if not depth or rng.randrange(6) == 0:
                if rng.randrange(4) == 0:
                    return rng.randint(-4, 4)
                return "col", source, rng.randrange(4)
            if rng.randrange(6) == 0:
                return (rng.choice(("+", "-")), ("col", source, rng.randrange(4)),
                        ("col", source, rng.randrange(4)))
            return rng.choice(("+", "-", "*", "*")), draw(depth - 1), draw(depth - 1)

        check(tuple(tables), draw(4))


def large_products():
    # No enumeration. Each of the 2**80 choices has the same value.
    v = 1_000_000
    table = ((v, -v, 1, 0),) * 1024
    tables = (table,) * 8
    choices = 1024**8
    fields = tuple(("col", i, 0) for i in range(8))
    check(tables, 1, choices)
    check(tables, multiply(fields + (("col", 0, 1),) * 3), -(v**11) * choices)
    check(tables, multiply((fields[0],) * 64), (v**64) * choices)
    expr = multiply(tuple(("+", field, i + 1) for i, field in enumerate(fields)))
    check(tables, expr, choices * prod(v + j for j in range(1, 9)))


if __name__ == "__main__":
    hand_checks()
    local_operations()
    seeded()
    large_products()
    print("Hand checks, local operations, 320 seeded cases and large products passed.")
