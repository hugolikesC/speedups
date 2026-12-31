"""Check branch partitions, literal totals and large polynomial identities."""

from itertools import product
from math import comb
import operator
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import _runs, solve


OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul}
TESTS = {"==": operator.eq, "!=": operator.ne, "<": operator.lt,
         "<=": operator.le, ">": operator.gt, ">=": operator.ge}


def literal(tree, x):
    if type(tree) is int:
        return tree
    if tree == "x":
        return x
    if tree[0] == "if":
        _, op, a, b, c, yes, no = tree
        branch = yes if TESTS[op](a*x*x + b*x + c, 0) else no
        return literal(branch, x)
    op, p, q = tree
    return OPS[op](literal(p, x), literal(q, x))


def shape(tree):
    if type(tree) is int:
        assert abs(tree) <= 10**6
        return 1, 1, 0
    if tree == "x":
        return 1, 1, 1
    assert type(tree) is tuple
    if tree[0] == "if":
        _, relation, a, b, c, p, q = tree
        assert relation in TESTS
        assert all(type(v) is int and abs(v) <= 10**30 for v in (a, b, c))
    else:
        op, p, q = tree
        assert op in OPS
    lp, hp, dp = shape(p)
    lq, hq, dq = shape(q)
    return lp + lq + 1, max(hp, hq) + 1, dp + dq if tree[0] == "*" else max(dp, dq)


def verify(n, tree, expected=None):
    size, depth, degree = shape(tree)
    assert 0 <= n <= 10**15 and size <= 95 and depth <= 24 and degree <= 8
    if expected is None:
        assert n <= 100
        expected = sum(literal(tree, x) for x in range(n))
    actual = solve(n, tree)
    assert type(actual) is int and actual == expected, (n, tree, actual, expected)


def power(p, d):
    if d == 0:
        return 1
    out = p
    for _ in range(d - 1):
        out = ("*", out, p)
    return out


def partitions():
    triples = list(product((-3, -1, 0, 1, 2), (-11, -4, 0, 3, 7), (-8, -1, 0, 2, 8)))
    triples.extend(((1, -11, 30), (-1, 11, -30), (4, -36, 81),
                    (1, -8, 16), (1, -12, 27), (100, -1000, 2499),
                    (100, -900, 2024), (2, -13, 6), (-2, 13, -6)))
    for a, b, c in triples:
        for op in TESTS:
            tree = ("if", op, a, b, c, 7, -9)
            verify(13, tree)
            for lo, hi in ((0, 13), (3, 8), (5, 6), (6, 11)):
                expected = []
                for x in range(lo, hi):
                    value = literal(tree, x)
                    if expected and expected[-1][1] == value:
                        expected.pop()
                    expected.append((x + 1, value))
                assert list(_runs(tree, lo, hi)) == expected, (tree, lo, hi)


def mixtures():
    rng = Random(307)

    def factor():
        r, s = rng.randrange(-2, 20), rng.randrange(4, 30)
        a = rng.choice((-2, -1, 1, 3))
        guard = ("if", rng.choice(tuple(TESTS)), a, -a*(r+s),
                 a*r*s + rng.choice((-1, 0, 1)), ("*", -3, "x"), 5)
        return "+", guard, ("-", "x", 9)

    for i in range(84):
        tree = factor()
        for _ in range(i % 7 + 1):
            tree = ("*", tree, factor())
        verify(rng.randrange(4, 58), tree)

    for d in range(9):
        poly = ("*", ("+", 1, 2), power(("-", "x", 9), d))
        for n in range(20):
            verify(n, ("if", "<", 0, 1, -4, -3, poly))

    # Two outer controls switch across one another. The high-degree terms
    # on their common subinterval cancel only after multiplication.
    cube = power("x", 3)
    a = ("if", ">=", -1, 17, -52, cube, 3)
    b = ("if", "!=", 1, -16, 60, -7, cube)
    verify(40, ("-", ("*", a, b), ("*", b, a)))
    verify(24, ("*", a, ("if", ">", 0, 3, -17, ("+", b, "x"), 0)))
    for n in range(4):
        verify(n, ("if", "!=", 0, 0, 0, -7, power(("-", "x", 3), 8)))


def power_sum(lo, hi, d):
    # Summing (x+1)^(k+1) - x^(k+1) isolates the k-th moment.
    moments = []
    for k in range(d + 1):
        rhs = hi**(k + 1) - lo**(k + 1)
        rhs -= sum(comb(k + 1, j) * y for j, y in enumerate(moments))
        value, rem = divmod(rhs, k + 1)
        assert not rem
        moments.append(value)
    return moments[-1]


def long_ranges():
    n = 10**15
    lo, hi = n // 7, n - 11
    for d in range(2, 9):
        inside = power(("-", "x", 17), d)
        band = ("if", "<", 1, -lo - hi, lo*hi, inside, 0)
        verify(n, band, power_sum(lo + 1 - 17, hi - 17, d))

    # Two consecutive huge indices lie strictly between irrational roots.
    k = n // 2
    two = ("if", "<", 3, -3*(2*k+1), 3*k*(k+1)-1, power("x", 8), -1)
    verify(n - 2, two, k**8 + (k + 1)**8 - (n - 4))

    # Reflection maps odd powers to their negatives.
    count = ("*", ("*", 10**6, 10**6), 1000)
    centered = ("-", ("*", 2, "x"), ("-", count, 1))
    verify(n, ("+", power(centered, 7), 11), 11*n)

    # Two missing terms from an arithmetic progression inside another guard.
    i, j = n // 4, n // 3
    holes = ("if", "!=", 1, -i-j, i*j, "x", 0)
    outer = ("if", ">=", -1, lo+hi, -lo*hi, holes, 0)
    verify(n, outer, (lo+hi) * (hi-lo+1) // 2 - i - j)

    cap = 10**30
    # x(x-1) is nonnegative for all integers.
    never = ("if", "<=", cap, -cap, 1, -13, "x")
    verify(n - 1, never, (n - 1) * (n - 2) // 2)
    point = ("if", "==", -1, 2*hi, -hi*hi, power("x", 8), 0)
    verify(n, point, hi**8)

    # A shift by one destroys both integer roots of x(x-(n-1)).
    verify(n, ("if", "==", 1, 1 - n, 0, 5, 0), 10)
    verify(n, ("if", "==", 1, 1 - n, 1, 5, 0), 0)
    # (2x-1)(x-hi) has only one integer root.
    verify(n, ("if", "==", 2, -2 * hi - 1, hi, "x", 0), hi)


if __name__ == "__main__":
    partitions()
    mixtures()
    long_ranges()
