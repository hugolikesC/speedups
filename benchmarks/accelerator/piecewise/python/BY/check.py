"""Direct and analytic controls for rolling forward differences."""

import operator
import sys
from math import comb
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import _run, solve


TEST = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
        "!=": operator.ne, ">=": operator.ge, ">": operator.gt}
OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def literal(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, rel, a, b, c, left, right = node
        take = TEST[rel](a * x**2 + b * x + c, 0)
        return literal(left if take else right, x)
    op, left, right = node
    return OPS[op](literal(left, x), literal(right, x))


def times(items):
    if not items:
        return 1
    result = items[0]
    for part in items[1:]:
        result = ("*", result, part)
    return result


def factors(k, shift):
    return times([("+", "x", shift - j) for j in range(k)])


def random_expr(r, degree, depth):
    if depth == 0 or r.randrange(5) == 0:
        if degree and r.randrange(3):
            return "x"
        return r.choice((-1000000, -5, -1, 0, 3, 11, 1000000))
    tag = r.choice(("if", "if", "+", "-", "*", "*"))
    if tag == "if":
        u, v = r.randint(-3, 22), r.randint(-3, 22)
        a = r.choice((-4, -1, 0, 0, 1, 3))
        b = -a * (u + v) if a else r.randrange(-5, 6)
        c = a * u * v if a else -b * u
        c += r.choice((-1, 0, 0, 1))
        return ("if", r.choice(tuple(TEST)), a, b, c,
                random_expr(r, degree, depth - 1), random_expr(r, degree, depth - 1))
    p = q = degree
    if tag == "*":
        p = r.randrange(degree + 1)
        q -= p
    return (tag, random_expr(r, p, depth - 1), random_expr(r, q, depth - 1))


def tiny_cases():
    yield 12, ("if", "<", 0, 1, -10, ("*", 2, "x"), 25)
    for rel in TEST:
        for a in (-3, -1, 0, 1, 4):
            for b in (-12, -5, -1, 0, 2, 9, 13):
                for c in (-25, -6, -1, 0, 1, 8, 20):
                    yield 18, ("if", rel, a, b, c, factors(2, 3), -1)
        for a, b, c in ((10**30, -(10**30), 0), (0, -(10**30), 10**30),
                        (-1, 11, -30), (1, -14, 49), (4, -20, 25)):
            yield 23, ("if", rel, a, b, c, factors(8, 1), factors(5, -4))

    # Exercise each split of the degree budget, including truncated products.
    for p in range(9):
        a = factors(p, 5)
        b = factors(8 - p, -2)
        for width in range(13):
            yield width, ("*", a, b)
            yield 19 + width, ("*", a, ("if", "<", 0, 1, -19, 0, b))

    # Different partitions on the two sides of a product.
    u = ("if", "<=", -1, 18, -65, factors(4, 2), factors(3, 6))
    v = ("if", "!=", 1, -15, 56, factors(4, -1), -7)
    for n in (0, 1, 3, 7, 8, 9, 12, 13, 14, 17, 34):
        yield n, ("*", u, v)
        yield n, ("*", ("-", u, u), v)
        yield n, ("-", ("*", u, v), ("*", v, u))

    chain = "x"
    for j in range(23):
        chain = ("if", "!=", 1, -2 * j, j * j, chain, -j)
    yield 31, chain

    rng = Random(903547)
    for _ in range(240):
        yield rng.randrange(41), random_expr(rng, 8, 5)


def tail_cases():
    # Only the last 22 indices need direct evaluation for these totals.
    n = 10**15
    start = n - 22
    for rel in TEST:
        for a in (-1, 1):
            for lo, hi in ((start, start + 1), (n - 9, n - 9), (n - 17, n - 2)):
                for delta in (-1, 0, 1):
                    side = ("if", rel, a, -a * (lo + hi), a * lo * hi + delta,
                            factors(3, 1), factors(4, -2))
                    product = ("*", factors(4, -5), side)
                    tree = ("if", ">=", 0, 1, -start, product, -11)
                    expected = -11 * start + sum(literal(product, x) for x in range(start, n))
                    yield n, tree, expected


def wide_cases():
    n = 10**15
    odd = ("+", ("*", 2, "x"), 1)
    yield n, times([odd] * 3), n * n * (2 * n * n - 1)

    lo, hi = n // 4, n - 17
    # Falling factorials are 8! times the binomial coefficient of order 8.
    block = ("if", "<=", 1, 1 - lo - hi, lo * (hi - 1), factors(8, 0), 0)
    yield n, block, 40320 * (comb(hi, 9) - comb(lo, 9))

    x8 = times(["x"] * 8)
    p, q = n - 2, n - 1
    yield n, ("if", "!=", -1, p + q, -p * q, 3, x8), 3 * p + p**8 + q**8

    cut = n - 13
    near = ("if", "<", 0, n, 1 - n * cut, "x", ("-", 0, "x"))
    yield n, near, cut * (cut - 1) - n * (n - 1) // 2

    def squares(k):
        return k * (k - 1) * (2 * k - 1) // 6

    change = n // 2
    window = ("if", ">", -1, lo - 1 + hi, -(lo - 1) * hi, "x", 0)
    multiplier = ("if", ">=", 0, 1, -change, -7, "x")
    expected = squares(change) - squares(lo) - 7 * (hi - change) * (hi + change - 1) // 2
    yield n - 1, ("*", window, multiplier), expected

    # Exactly one integer lies strictly between these two nonintegral roots.
    r = n // 3
    yield n - 2, ("if", "<", 4, -8 * r, 4 * r**2 - 1, x8, 0), r**8

    # Reversed sign and a repeated root, with a large negative coefficient.
    big = times([-1000000] * 19)
    spike = ("if", "==", -1, 2 * r, -(r**2), "x", 0)
    yield n, ("*", big, spike), -(10**114) * r

    # This factor vanishes on the entire second half.
    half = ("if", "<", 0, 1, -change, "x", 0)
    yield n, ("*", half, half), squares(change)


def verify(n, expr, want):
    got = solve(n, expr)
    assert type(got) is int and got == want, (n, expr, got, want)


def verify_runs(expr, values):
    start = 0
    while start < len(values):
        stop, differences = _run(expr, start, len(values))
        assert start < stop <= len(values)
        assert 1 <= len(differences) <= min(9, stop - start)
        # Recover every value by advancing all differences one step.
        for x in range(start, stop):
            assert differences[0] == values[x], (expr, start, stop, x)
            for j in range(len(differences) - 1):
                differences[j] += differences[j + 1]
        start = stop


if __name__ == "__main__":
    for small, (n, expr) in enumerate(tiny_cases(), 1):
        values = [literal(expr, x) for x in range(n)]
        verify(n, expr, sum(values))
        verify_runs(expr, values)
    for tails, (n, expr, expected) in enumerate(tail_cases(), 1):
        verify(n, expr, expected)
    for wide, (n, expr, expected) in enumerate(wide_cases(), 1):
        verify(n, expr, expected)
    print(small, "small cases,", tails, "late intervals and", wide, "analytic checks passed")
