"""Independent small Cartesian sums and large algebraic boundary cases."""

import sys
from itertools import product
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def value(expr, rows):
    if type(expr) is int:
        return expr
    op, left, right = expr
    if op == "col":
        return rows[left][right]
    a = value(left, rows)
    b = value(right, rows)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    assert op == "*"
    return a * b


def shape(expr):
    if type(expr) is int or expr[0] == "col":
        return 1, 1, 1
    op, a, b = expr
    na, da, ta = shape(a)
    nb, db, tb = shape(b)
    return 1 + na + nb, 1 + max(da, db), ta * tb if op == "*" else ta + tb


def compare(tables, expr, expected=None):
    nodes, depth, terms = shape(expr)
    assert nodes <= 127 and depth <= 32 and terms <= 256
    direct = sum(value(expr, rows) for rows in product(*tables))
    if expected is not None:
        assert direct == expected, (expr, direct, expected)
    result = solve(tables, expr)
    assert type(result) is int and result == direct, (tables, expr, result, direct)


def examples():
    a = ((-2, 3, 1, 9), (2, -3, 4, 1), (0, 99, -5, 2))
    b = ((7, -6, 8, 3),) * 2
    c = ((1, 4, 0, 0), (-9, 0, 1, 2), (1, 4, 0, 0))
    x, y, z = (("col", i, 0) for i in range(3))
    u, v = ("col", 0, 1), ("col", 0, 2)
    compare((a, b), x, 0)
    compare((a, b), ("*", x, u), -24)
    compare((a, b), ("*", x, x), 16)
    compare((a, b), ("*", 0, x), 0)
    compare((a, b, c), -5, -90)
    compare((a, (), c), x, 0)
    compare(((),), 19, 0)
    compare((a, b, c), ("*", ("+", x, y), ("-", y, z)))
    compare((a, b, c), ("*", ("+", x, u), ("-", z, v)))
    compare((a, b, c), ("*", ("*", x, u), ("*", v, x)))
    compare((a, b, c), ("*", ("+", ("*", x, 3), v), ("-", u, x)))
    compare((a, b, c), ("-", ("*", x, y), ("*", y, x)), 0)
    compare((a, b[:1], c), ("*", ("+", x, y), ("+", ("*", z, x), 5)))

    # Force a long addition spine, and the maximum number of leaves.
    deep = x
    for _ in range(31):
        deep = ("-", deep, u)
    compare((a,), deep)
    wide = x
    for _ in range(6):
        wide = ("*", wide, wide)
    compare((((1000000, 1, 2, 3), (-1000000, 4, 5, 6)),), wide, 2 * 10**384)

    for base in (("+", x, y), ("-", x, u)):
        expr = base
        for _ in range(3):
            expr = ("*", expr, expr)
        compare((a, b), expr)

    # Signed binomial coefficients with an overlapping remaining factor.
    factor = ("-", ("+", u, y), x)
    expr = ("*", x, z)
    for _ in range(5):
        expr = ("*", expr, factor)
        compare((a, b, c), expr)

    # A connected product without a factor mentioning all eight tables.
    cols = tuple(("col", i, i % 4) for i in range(8))
    chain = ("+", cols[0], cols[1])
    for i in range(1, 8):
        chain = ("*", chain, ("+", cols[i], cols[(i + 1) % 8]))
    compare((a[:2],) * 8, chain)


def local_shapes():
    rows = ((-3, 2, 5, 11), (7, 0, -8, 4), (10, -4, 1, -2))
    cols = tuple(("col", 0, i) for i in range(4))
    # All orders of small signed pairs, including equal and reused columns.
    pairs = tuple(product(("+", "-"), cols, cols))
    for left in cols + pairs:
        for right in cols + pairs:
            compare((rows,), ("*", left, right))
    for size in (3, 4):
        for sequence in product(cols, repeat=size):
            expr = sequence[0]
            for col in sequence[1:]:
                expr = ("*", expr, col)
            compare((rows,), expr)


def large():
    block = ((1000000, -1000000, 1, 1),) * 65536
    tables = (block,) * 8
    choices = 65536**8
    assert solve(tables, -3) == -3 * choices
    expr = ("*", ("col", 0, 0), ("col", 7, 1))
    assert solve(tables, expr) == -(10**12) * choices
    assert solve(tables[:-1] + ((),), 123) == 0


def generated(seed):
    rng = Random(seed)
    count = rng.randrange(1, 5)
    tables = []
    for i in range(count):
        rows = []
        for j in range(rng.choice((1, 2, 2, 3))):
            a, b = rng.randrange(-6, 7), rng.randrange(-4, 5)
            row = (a, b, a - b, a * b)
            rows.append(rows[0] if j and rng.randrange(5) == 0 else row)
        tables.append(tuple(rows))
    if seed % 37 == 0:
        tables[rng.randrange(count)] = ()

    def draw(depth, budget):
        if not depth or rng.randrange(5) == 0:
            if rng.randrange(4) == 0:
                return rng.randrange(-5, 6)
            return ("col", rng.randrange(count), rng.randrange(4))
        op = "*" if budget == 1 else rng.choice(("*", "*", "-", "+"))
        if op == "*":
            left = rng.randint(1, min(16, budget))
            right = budget // left
        else:
            left = rng.randrange(1, budget)
            right = budget - left
        return op, draw(depth - 1, left), draw(depth - 1, right)

    return tuple(tables), draw(6, 256)


if __name__ == "__main__":
    examples()
    local_shapes()
    large()
    for seed in range(320):
        compare(*generated(seed))
    print("Hand cases and 320 seeded exhaustive comparisons passed.")
