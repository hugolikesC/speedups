"""Exact small cross products and larger cases with known totals."""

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
    a = evaluate(left, rows)
    b = evaluate(right, rows)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    assert op == "*"
    return a * b


def exhaustive(tables, expr):
    return sum(evaluate(expr, rows) for rows in product(*tables))


def expect(tables, expr, answer):
    actual = solve(tables, expr)
    assert type(actual) is int and actual == answer, (expr, actual, answer)


def combine(op, nodes):
    if len(nodes) == 1:
        return nodes[0]
    mid = len(nodes) // 2
    return op, combine(op, nodes[:mid]), combine(op, nodes[mid:])


def examples():
    x, y, z, w = (("col", 0, i) for i in range(4))
    paired = ((2, 3, 4, 5), (-2, -3, 4, -5))
    unused = ((0, 0, 0, 0),) * 7
    expect((paired, ()), x, 0)
    expect(((),), 17, 0)
    expect((paired, unused), -9, -126)
    expect((paired, unused), ("*", x, y), 84)
    expect((paired,), ("*", x, x), 8)
    expect((paired,), ("-", ("*", x, y), ("*", y, x)), 0)
    expect((paired,), ("+", x, y), 0)
    expect((paired,), ("*", ("*", x, y), ("*", z, w)), 0)
    expect((paired, paired), ("-", x, ("col", 1, 0)), 0)
    expect((paired, unused), ("+", x, 5), 70)
    expect((unused, paired), ("col", 1, 2), 56)
    expect((paired[:1], unused[:1]), ("-", ("*", x, y), 10), -4)
    # Eliminate the last input, cancel one coefficient and finish with
    # a single product. The unused middle table must still contribute.
    last = ("col", 2, 0)
    folded = ("+", ("*", last, x), ("*", x, y))
    expect((paired, unused, paired), folded, 168)
    expect((paired, unused, paired), ("+", folded, ("*", y, z)), 168)

    # A prefix can be a requested result, a branch or both. Distinct
    # powers also share a stem. The longer case spans block boundaries.
    terms = ((x, y), (x, y, y), (x, y, z), (x, y, w),
             (x, y, y, y, y, y, z), (x, y, y, y, y, y, w))
    expr = combine("+", tuple(combine("*", t) for t in terms))
    period = ((1, 2, 3, 4), (-3, -2, 1, -3), (0, 0, 1, 0), (4, 1, -5, 0))
    one = sum(a * b * (1 + b + c + d + b**4 * (c + d)) for a, b, c, d in period)
    expect((period,), expr, one)
    expect((period * 4097,), expr, one * 4097)

    # All 256 terms are local. Collection leaves the 35 degree-four
    # monomials, including correlated powers and every column order.
    linear = combine("+", (x, y, z, w))
    fourth = combine("*", (linear,) * 4)
    rich = period + ((-1_000_000, 7, -1_000_000, 4),)
    expect((rich,), fourth, sum(sum(row)**4 for row in rich))

    # A balanced expression with the maximum 64 leaves in the top byte.
    limit = 1_000_000
    extremes = ((0, 0, 0, limit), (0, 0, 0, -limit))
    degree64 = combine("*", (("col", 7, 3),) * 64)
    expect((paired,) * 7 + (extremes,), degree64, 256 * limit**64)

    # 256 distributed terms and 4096**8 possible row choices.
    factors = tuple(("+", ("col", i, 0), ("col", i, 1)) for i in range(8))
    block = ((1, 3, 0, 0), (4, -5, 0, 0)) * 2048
    expect((block,) * 8, combine("*", factors), (3 * 2048)**8)


def random_expr(rng, count, leaves):
    if leaves == 1:
        if rng.randrange(4) == 0:
            return rng.choice((-1_000_000, -2, -1, 0, 1, 2, 1_000_000))
        return "col", rng.randrange(count), rng.randrange(4)
    split = rng.randrange(1, leaves)
    op = rng.choice(("+", "-", "*", "*"))
    return (op, random_expr(rng, count, split),
            random_expr(rng, count, leaves - split))


def compare():
    # With at most 15 leaves, even a product of five three-way sums
    # has only 243 terms before collection.
    for seed in range(400):
        rng = Random(seed)
        tables = []
        for i in range(rng.randint(1, 5)):
            rows = []
            for _ in range(rng.randint(1, 3)):
                if rows and rng.randrange(5) == 0:
                    rows.append(rows[0])
                else:
                    rows.append(tuple(rng.randint(-6, 6) for _ in range(4)))
            tables.append(tuple(rows))
        if seed % 29 == 0:
            tables[rng.randrange(len(tables))] = ()
        tables = tuple(tables)
        expr = random_expr(rng, len(tables), rng.randint(1, 15))
        answer = exhaustive(tables, expr)
        actual = solve(tables, expr)
        assert type(actual) is int and actual == answer, (seed, expr, actual, answer)


def dense_products():
    # Exercise branching and cancellation at the full distribution limit.
    for seed in range(400, 500):
        rng = Random(seed)
        count = rng.randint(1, 3)
        tables = tuple(
            tuple(tuple(rng.randint(-30, 30) for _ in range(4)) for _ in range(3))
            for _ in range(count)
        )
        factors = []
        for _ in range(4):
            terms = tuple(("col", rng.randrange(count), rng.randrange(4)) for _ in range(4))
            factors.append(combine(rng.choice(("+", "-")), terms))
        expr = combine("*", factors)
        expect(tables, expr, exhaustive(tables, expr))


if __name__ == "__main__":
    examples()
    compare()
    dense_products()
