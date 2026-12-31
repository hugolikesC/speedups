"""Compare against direct expression evaluation on small Cartesian products."""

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
    x = evaluate(a, choice)
    y = evaluate(b, choice)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    return x * y


def compare(tables, expr, expected=None):
    brute = sum(evaluate(expr, rows) for rows in product(*tables))
    if expected is not None:
        assert brute == expected
    result = solve(tables, expr)
    assert type(result) is int and result == brute, (tables, expr, result, brute)


def multiply(factors):
    if len(factors) == 1:
        return factors[0]
    mid = len(factors) // 2
    return "*", multiply(factors[:mid]), multiply(factors[mid:])


def hand_checks():
    x, y, z = ("col", 0, 0), ("col", 0, 1), ("col", 1, 0)
    a = ((2, 3, 0, 0), (-2, -5, 0, 0), (2, 3, 0, 0))
    b = ((5, 0, 0, 0), (-1, 0, 0, 0))
    compare((a, ()), x, 0)
    compare(((),), 17, 0)
    compare((a, b), -7, -42)
    compare((a, b), x, 4)
    compare((a, b), ("*", x, y), 44)
    compare((a, b), ("*", x, x), 24)
    compare((a, b), ("*", x, z), 8)
    compare((a, b), ("-", ("*", x, y), ("*", y, x)), 0)
    compare((a, b), ("*", ("+", x, z), ("-", x, z)), -54)
    compare((a, b[:1]), ("*", ("-", z, 5), x), 0)
    compare((b, a), x, 12)
    compare((a,), multiply((x, y, x, y, x, x)), 16 * (9 + 25 + 9))

    # Full 127-node products, with all powers evaluated on a single row.
    extreme = ((10**6, 2, -3, 4), (-(10**6), 2, 3, 4))
    compare((extreme,), multiply((x,) * 64), 2 * 10**384)
    fields = tuple(("col", 0, i) for i in range(4))
    compare((extreme,), multiply(fields * 16), 2 * (24 * 10**6)**16)
    deep = x
    for _ in range(31):
        deep = ("-", deep, -1)
    compare((a,), deep, 95)


def random_expr(rng, sources, depth):
    # At depth four even a full tree distributes to at most 256 terms.
    if not depth or rng.randrange(7) == 0:
        if rng.randrange(5) == 0:
            return rng.choice((-10**6, -3, 0, 1, 10**6))
        return "col", rng.randrange(sources), rng.randrange(4)
    return (rng.choice(("+", "-", "*", "*")),
            random_expr(rng, sources, depth - 1),
            random_expr(rng, sources, depth - 1))


def seeded():
    for seed in range(360):
        rng = Random(seed)
        sources = rng.randint(1, 4)
        tables = []
        for i in range(sources):
            rows = []
            for _ in range(rng.randint(1, 4)):
                if rows and rng.randrange(5) == 0:
                    rows.append(rng.choice(rows))
                else:
                    rows.append(tuple(rng.randint(-7, 7) for _ in range(4)))
            tables.append(tuple(rows))
        if seed % 29 == 0:
            tables[-1] = ()
        compare(tuple(tables), random_expr(rng, sources, 4))


def large_products():
    # Eight independent choices among 65,536 rows imply 2**128 combinations.
    block = ((-3, 2, 0, 0), (5, 2, 0, 0)) * 32768
    tables = (block,) * 8
    assert solve(tables, -1) == -(2**128)
    factors = tuple(("+", ("col", i, 0), ("col", i, 1)) for i in range(8))
    # Each row contributes -1 or 7 to its factor. Each source sums to 3 * 65536.
    assert solve(tables, multiply(factors)) == (3 * 65536)**8
    # Collect 128 terms with their reordered negatives before any row scan.
    forward = multiply(factors[:7])
    backward = multiply(factors[:7][::-1])
    assert solve(tables, ("-", forward, backward)) == 0
    assert solve(tables, ("*", ("col", 0, 0), ("col", 0, 0))) == 17 * 2**128


if __name__ == "__main__":
    hand_checks()
    seeded()
    large_products()
    print("Passed hand checks, 360 seeded comparisons and large products")
