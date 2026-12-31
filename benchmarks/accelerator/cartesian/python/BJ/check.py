"""Differential checks and large closed-form answers for expression sums."""

import sys
from itertools import product
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def evaluate(node, rows):
    if type(node) is int:
        return node
    op, left, right = node
    if op == "col":
        return rows[left][right]
    x, y = evaluate(left, rows), evaluate(right, rows)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    return x * y


def brute(tables, expr):
    return sum(evaluate(expr, rows) for rows in product(*tables))


def multiply(factors):
    if len(factors) == 1:
        return factors[0]
    split = len(factors) // 2
    return "*", multiply(factors[:split]), multiply(factors[split:])


def hand_checks():
    a = ((2, 3, 0, 0), (-2, 5, 0, 0))
    b = ((1, 2, 0, 0), (4, -1, 0, 0), (1, 2, 0, 0))
    unused = ((0, 0, 0, 0),) * 4
    x, y = ("col", 0, 0), ("col", 0, 1)
    z, v = ("col", 1, 0), ("col", 1, 1)
    assert solve((a, ()), 7) == 0
    assert solve(((), b), z) == 0
    assert solve((a, b), -1_000_000) == -6_000_000
    assert solve((a, b, unused), ("+", y, z)) == 144
    assert solve((a, b), ("*", x, y)) == -12
    assert solve((a,), ("*", x, x)) == 8
    assert solve((a,), ("*", ("*", x, x), y)) == 32
    assert solve((a, b), ("*", ("+", x, z), ("+", y, v))) == 36
    assert solve((a, b), ("-", ("*", x, z), ("*", z, x))) == 0
    assert solve((a, b), ("+", ("*", x, z), v)) == 6
    assert solve((a,), ("+", ("-", x, x), 3)) == 6
    assert solve((a, (b[1],)), ("*", y, ("-", z, v))) == 40

    mixed = ((2, -3, 4, -5), (-2, 1, -1, 3), (0, 1, 1, 1))
    powers = tuple(("col", 0, k) for k in range(4) for _ in range(k + 1))
    assert solve((mixed,), multiply(powers)) == 720_162
    deep = x
    for _ in range(31):
        deep = ("*", x, deep)
    assert solve((a,), deep) == 2**33

    # All 64 leaves occupy the highest field. The expression has 127 nodes.
    extreme = ((0, 0, 0, 1_000_000), (0, 0, 0, -1_000_000))
    power = multiply((("col", 7, 3),) * 64)
    assert solve((a,) * 7 + (extreme,), power) == 2**8 * 1_000_000**64

    # The eight independent factors have 256 terms if distributed globally.
    block = ((1_000_000, -1_000_000, 0, 0),) * 1024
    factors = tuple(("-", ("col", i, 0), ("col", i, 1)) for i in range(8))
    assert solve((block,) * 8, multiply(factors)) == (1024 * 2_000_000) ** 8

    # Here all eight sources occur on both sides of the final multiplication.
    shared = ((2, 3, 5, 0), (1, 6, 7, 0))
    sums = tuple(("+", ("col", i, 0), ("col", i, 1)) for i in range(8))
    weights = tuple(("col", i, 2) for i in range(8))
    expr = ("*", multiply(sums), multiply(weights))
    assert solve((shared,) * 8, expr) == (5 * 5 + 7 * 7) ** 8

    # Projecting the first source cancels both terms, even with later sources open.
    cancel = ((1, 2, 0, 0), (3, 2, 0, 0))
    assert solve((cancel, b), ("-", ("*", x, z), ("*", y, z))) == 0
    assert solve((cancel, b), ("+", ("*", ("-", x, y), z), v)) == 6


def seeded(seed):
    rng = Random(seed)
    count = rng.randint(1, 5) if seed < 400 else rng.randint(6, 8)
    max_rows = 4 if count <= 5 else 2
    tables = []
    for _ in range(count):
        rows = []
        for _ in range(rng.randint(1, max_rows)):
            x, y = rng.randint(-6, 6), rng.randint(-6, 6)
            rows.append((x, y, x - y, x * y))
        tables.append(tuple(rows))
    if seed % 31 == 0:
        tables[rng.randrange(count)] = ()

    def tree(depth):
        if not depth or rng.randrange(9) == 0:
            if rng.randrange(5) == 0:
                return rng.randint(-3, 3)
            return "col", rng.randrange(count), rng.randrange(4)
        op = rng.choice(("+", "-", "*", "*"))
        left = tree(depth - 1)
        right = left if rng.randrange(9) == 0 else tree(depth - 1)
        return op, left, right

    # Four levels of operators allow at most 256 fully distributed terms.
    return tuple(tables), tree(4)


if __name__ == "__main__":
    hand_checks()
    for seed in range(500):
        tables, expr = seeded(seed)
        actual = solve(tables, expr)
        assert type(actual) is int and actual == brute(tables, expr), (seed, tables, expr)
    print("Hand checks and 500 seeded comparisons passed")
