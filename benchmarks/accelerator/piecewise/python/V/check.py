"""Check exact totals against literal costs and independent identities."""

from math import comb, isqrt
from operator import add, eq, ge, gt, le, lt, mul, ne, sub
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import _isqrt, solve


TESTS = {"<": lt, "<=": le, "==": eq, "!=": ne, ">=": ge, ">": gt}
OPS = {"+": add, "-": sub, "*": mul}
LIMIT = 10**15
CAP = 10**30


def literal(tree, x):
    if type(tree) is int:
        return tree
    if tree == "x":
        return x
    if tree[0] == "if":
        _, op, a, b, c, yes, no = tree
        take = TESTS[op](a * x * x + b * x + c, 0)
        return literal(yes if take else no, x)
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
        assert all(type(v) is int and abs(v) <= CAP for v in (a, b, c))
    else:
        assert tree[0] in OPS
        _, p, q = tree
    np, hp, dp = shape(p)
    nq, hq, dq = shape(q)
    return np + nq + 1, max(hp, hq) + 1, dp + dq if tree[0] == "*" else max(dp, dq)


def compare(n, tree, expected=None):
    size, depth, degree = shape(tree)
    assert type(n) is int and 0 <= n <= LIMIT
    assert size <= 95 and depth <= 24 and degree <= 8
    if expected is None:
        assert n < 100
        expected = sum(literal(tree, x) for x in range(n))
    actual = solve(n, tree)
    assert type(actual) is int and actual == expected, (n, tree, expected, actual)


def power(base, d):
    result = base
    for _ in range(1, d):
        result = ("*", result, base)
    return result


def arithmetic():
    # Perfect squares and both neighbors up through the discriminant limit.
    for r in (0, 1, 2, 3, 4, 7, 8, 9, 63, 64, 2**50, CAP, isqrt(5 * CAP * CAP)):
        for n in (r*r - 1, r*r, r*r + 1):
            if n >= 0:
                assert _isqrt(n) == isqrt(n)
    for bits in range(1, 203):
        n = (1 << bits) - 1
        assert _isqrt(n) == isqrt(n)

    # Each degree is checked separately, including the zero lower endpoint.
    for d in range(9):
        tree = power("x", d) if d else 1
        for n in range(d + 3):
            compare(n, tree)


def guards():
    triples = (
        (0, 0, 0), (0, 0, -1), (0, 0, 3), (0, -2, 11), (0, 3, -6),
        (0, -1, 0), (0, 1, -9), (1, 0, 0), (1, -6, 9), (-1, 6, -9),
        (1, -9, 18), (-1, 9, -18), (1, -7, 12), (1, -4, 5),
        (1, -8, 14), (-1, 8, -14), (2, -7, 3), (2, -9, 4),
        (100, -1000, 2499), (100, -900, 2024), (CAP, -CAP, 0),
    )
    for relation in TESTS:
        for a, b, c in triples:
            tree = ("if", relation, a, b, c, ("+", 2, ("*", 3, "x")),
                    ("-", -11, ("*", "x", "x")))
            for n in (0, 1, 2, 9, 13):
                compare(n, tree)


def mixed_trees():
    rng = Random(715)

    def make(height, degree):
        if not height or rng.randrange(8) == 0:
            if degree and rng.randrange(2):
                return "x"
            return rng.choice((-10**6, -3, 0, 1, 7, 10**6))
        op = rng.choice(("+", "-", "*", "*", "if", "if", "if"))
        if op == "*":
            split = rng.randrange(degree + 1)
            return op, make(height - 1, split), make(height - 1, degree - split)
        p = make(height - 1, degree)
        q = make(height - 1, degree)
        if op != "if":
            return op, p, q
        a = rng.choice((-3, -1, 0, 0, 1, 2))
        u = rng.randint(-2, 25)
        v = rng.randint(-2, 25)
        b = -a * (u + v) if a else rng.randint(-3, 3)
        c = a * u * v if a else -b * u
        c += rng.choice((0, 0, -1, 1))
        return "if", rng.choice(tuple(TESTS)), a, b, c, p, q

    for _ in range(160):
        compare(rng.randrange(2, 34), make(5, 8))

    for d in range(1, 9):
        p = power(("-", "x", 4), d)
        compare(19, ("if", "<", 1, -15, 15, p, -1))
        compare(17, ("-", p, p))

    # Twenty-three nested tests with adjacent equality hits reach both limits.
    tree = 0
    for k in range(23):
        root = 2 * k
        yes = k + 1 if k == 0 else ("*", k + 1, "x")
        if k in (2, 3):
            yes = ("+", yes, -7)
        tree = ("if", "==", 1, -2 * root - 1, root * (root + 1), yes, tree)
    assert shape(tree) == (95, 24, 1)
    compare(61, tree)


def large():
    n = LIMIT
    x = "x"
    # A degree-eight falling factorial sums by the binomial identity.
    falling = x
    for j in range(1, 8):
        falling = ("*", falling, ("-", x, j))
    i, j = n // 3, n - 2
    compare(n, ("if", "<=", 1, -i-j, i*j, falling, 0),
            40320 * (comb(j + 1, 9) - comb(i, 9)))
    compare(n, ("-", power(("+", x, 1), 8), power(x, 8)), n**8)

    # A double root, two separated roots and a narrow nonsquare interval.
    r = n - 1
    compare(n, ("if", "==", -1, 2*r, -r*r, ("-", 17, power(x, 8)), 0), 17 - r**8)
    compare(n, ("if", "!=", 1, -r, 0, ("-", x, 42), -13),
            n * (n - 1) // 2 - 42*n - r + 58)
    r = n - 4
    compare(n, ("if", ">", 1, -2*r, r*r-2, ("-", 0, 7), ("+", ("*", x, x), 1)),
            -7 * (n - 3) + 3*r*r + 5)

    # Two overlapping linear guards contribute only on [i,j).
    i, j = n // 5, 4*n // 5
    left = ("if", ">=", 0, -3, 3*j-1, 2, 0)
    right = ("if", ">", 0, 5, 1-5*i, ("-", x, 12), 0)
    compare(n, ("*", left, right), (j-i) * (i+j-1-24))
    compare(n - 1, ("if", "<=", CAP, CAP, -CAP, -5, 7), -5 + 7 * (n - 2))


def check():
    arithmetic()
    guards()
    mixed_trees()
    large()


if __name__ == "__main__":
    check()
