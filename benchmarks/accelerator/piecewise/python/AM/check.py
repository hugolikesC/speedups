"""Compare against literal costs and independently derived long totals."""

import operator
import sys
from math import comb
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


RELATIONS = {
    "<": operator.lt, "<=": operator.le, "==": operator.eq,
    "!=": operator.ne, ">=": operator.ge, ">": operator.gt,
}
OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def literal(expr, x):
    if not isinstance(expr, tuple):
        return x if expr == "x" else expr
    if expr[0] == "if":
        _, op, a, b, c, yes, no = expr
        test = RELATIONS[op](a * x**2 + b * x + c, 0)
        return literal(yes if test else no, x)
    op, left, right = expr
    return OPS[op](literal(left, x), literal(right, x))


def check(n, expr, expected):
    actual = solve(n, expr)
    assert type(actual) is int and actual == expected, (n, expr, expected, actual)


def product(factors):
    value = factors[0]
    for factor in factors[1:]:
        value = ("*", value, factor)
    return value


def random_tree(rng, depth, degree):
    if not depth or rng.randrange(6) == 0:
        if degree and rng.randrange(2):
            return "x"
        return rng.choice((-1_000_000, -3, 0, 4, 1_000_000))
    op = rng.choice(("+", "-", "*", "*", "if", "if", "if"))
    d = depth - 1
    if op == "*":
        k = rng.randrange(degree + 1)
        return op, random_tree(rng, d, k), random_tree(rng, d, degree - k)
    u = random_tree(rng, d, degree)
    v = random_tree(rng, d, degree)
    if op != "if":
        return op, u, v
    i, j = rng.randrange(-3, 22), rng.randrange(-3, 22)
    a = rng.randrange(-3, 4)
    b = -a * (i + j) if a else rng.randrange(-3, 4)
    c = (a * i * j if a else -b * i) + rng.choice((-1, 0, 0, 1))
    return "if", rng.choice(tuple(RELATIONS)), a, b, c, u, v


def staircase(lo, hi):
    if hi == lo + 1:
        return "x" if lo % 2 else lo
    mid = (lo + hi) // 2
    return "if", "<", 0, 1, -mid, staircase(lo, mid), staircase(mid, hi)


def small_cases():
    yield 12, ("if", "<", 0, 1, -10, ("*", 2, "x"), 25)
    # Two overlapping 47-node trees reach the node limit.
    yield 48, ("*", staircase(0, 24), staircase(5, 29))
    chain = "x"
    for threshold in range(23, 0, -1):
        chain = ("if", ">=", 0, 1, -threshold, chain, -threshold)
    yield 31, chain
    tests = (
        (0, 0, 0), (0, 0, -1), (0, 0, 1), (0, 3, -12),
        (0, -3, 11), (0, -1, 0), (0, 1, -17), (0, 10**30, -10**30),
        (1, -10, 25), (-1, 10, -25), (1, -9, 20), (-1, 8, -15),
        (2, -13, 15), (4, -20, 25), (9, -9, 2), (1, -8, 14),
        (1, -4, 5), (1, -8, 0), (-10**30, 10**30, 0), (-3, 8, 8),
    )
    overlap = ("if", "!=", 1, -10, 21, ("+", "x", 2), -7)
    for op in RELATIONS:
        for abc in tests:
            gate = ("if", op, *abc, ("-", ("*", 2, "x"), 7), ("+", ("*", "x", "x"), 13))
            for n in (0, 1, 2, 3, 4, 11, 17, 22):
                yield n, gate
            yield 22, ("*", ("+", gate, 4), overlap)
            yield 22, ("*", gate, gate)
            yield 22, ("*", ("-", gate, gate), overlap)
    for degree in range(1, 9):
        p = product([("-", "x", 5)] * degree)
        for n in range(4, 15):
            yield n, p
        yield 31, ("if", "<=", 1, -14, 33, p, 0)
    rng = Random(517493)
    for _ in range(400):
        yield rng.randrange(33), random_tree(rng, 4, 8)


def long_cases():
    n = 10**15
    # Sum 8! times the number of ways to choose eight earlier indices.
    falling = product([("-", "x", k) for k in range(8)])
    yield n - 713, falling, 40320 * comb(n - 713, 9)

    # One double root and two adjacent roots near the end of the domain.
    r = n - 3
    yield n, ("if", "==", 1, -2*r, r*r, ("*", "x", "x"), -7), r*r - 7*(n - 1)
    yield n, ("if", ">=", -1, 2*r+1, -r*(r+1), 9, 3), 3*n + 12
    yield n, ("if", ">", -1, 2*r+1, -r*(r+1), 9, 3), 3*n

    # The two active factors overlap exactly on [lo, hi).
    lo, hi = n // 3, n - 11
    left = ("if", ">=", 0, 1, -lo, ("+", "x", 1), 0)
    right = ("if", ">", 0, -n, n*hi - 1, 2, 0)
    yield n, ("*", left, right), (hi - lo) * (lo + hi + 1)
    band = ("if", "<=", 1, -(lo + hi - 1), lo * (hi - 1), 1, 0)
    yield n, ("*", band, falling), 40320 * (comb(hi, 9) - comb(lo, 9))

    # A three-index window with its center removed.
    inside = ("if", "<", 1, -2*r, r*r - 2, "x", 0)
    sides = ("if", "!=", 1, -2*r, r*r, ("-", "x", 1), 0)
    yield n, ("*", inside, sides), (r - 1) * (r - 2) + (r + 1) * r

    # Both real roots lie strictly between consecutive integers.
    u = 10 * (n // 11)
    yield n, ("if", "<=", 100, -10*(2*u+3), (u+1)*(u+2), -1, 2), 2*n

    # A boundary less than one billionth of a unit from an integer.
    yield n, ("if", "<", 1, 0, -r*r-1, 1, 0), r + 1
    yield n, ("if", "<", 1, 0, -r*r+1, 1, 0), r

    # Both endpoints, and then two successive large-index spikes.
    yield n, ("if", "==", -1, n - 1, 0, -11, 77), 77 * (n - 2) - 22
    peaks = ("if", "==", 1, -(2*r+1), r*(r+1), 1, 0)
    high = product([("-", ("*", 1_000_000, "x"), 999_999)] * 8)
    first = 1_000_000 * r - 999_999
    yield n, ("*", high, peaks), first**8 + (first + 1_000_000)**8

    # Different comparisons define the same singleton.
    square = ("if", "<", 1, -2*r, r*r - 1, 5, -4)
    linear = ("if", "==", 0, -1, r, 5, -4)
    yield n, ("*", ("-", square, linear), high), 0


def main():
    small = large = 0
    for n, expr in small_cases():
        check(n, expr, sum(literal(expr, x) for x in range(n)))
        small += 1
    for args in long_cases():
        check(*args)
        large += 1
    assert small >= 370 and large >= 5
    print("Passed", small, "literal comparisons and", large, "analytic totals.")


if __name__ == "__main__":
    main()
