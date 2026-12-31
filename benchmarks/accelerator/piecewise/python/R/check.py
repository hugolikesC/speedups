"""Independent checks by literal arithmetic and whole-range identities."""

from math import comb
from pathlib import Path
from random import Random
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


OPS = ("<", "<=", "==", "!=", ">=", ">")


def literal(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, op, a, b, c, yes, no = node
        v = a * x * x + b * x + c
        test = {"<": v < 0, "<=": v <= 0, "==": v == 0,
                "!=": v != 0, ">=": v >= 0, ">": v > 0}
        return literal(yes if test[op] else no, x)
    op, left, right = node
    u, v = literal(left, x), literal(right, x)
    if op == "+":
        return u + v
    if op == "-":
        return u - v
    assert op == "*"
    return u * v


def shape(node):
    if type(node) is int:
        assert abs(node) <= 10**6
        return 1, 1, 0
    if node == "x":
        return 1, 1, 1
    if node[0] == "if":
        assert len(node) == 7 and node[1] in OPS
        assert all(type(k) is int and abs(k) <= 10**30 for k in node[2:5])
    else:
        assert len(node) == 3 and node[0] in ("+", "-", "*")
    nl, hl, dl = shape(node[-2])
    nr, hr, dr = shape(node[-1])
    return 1 + nl + nr, 1 + max(hl, hr), dl + dr if node[0] == "*" else max(dl, dr)


def check(n, expr, expected=None):
    size, depth, degree = shape(expr)
    assert 0 <= n <= 10**15 and size <= 95 and depth <= 24 and degree <= 8
    if expected is None:
        assert n < 100
        expected = sum(literal(expr, x) for x in range(n))
    actual = solve(n, expr)
    assert type(actual) is int and actual == expected, (n, expr, actual, expected)


def power(node, exponent):
    result = node
    for _ in range(exponent - 1):
        result = ("*", result, node)
    return result


def small():
    check(12, ("if", "<", 0, 1, -10, ("*", 2, "x"), 25), 140)
    for n in range(11):
        check(n, -1_000_000)
        for degree in range(1, 9):
            check(n, power("x", degree))
    patterns = (
        (0, 0, 0), (0, 0, 1), (0, 3, -6), (0, 4, -7),
        (1, 0, 0), (1, 0, -1), (1, 0, 1), (1, -8, 16),
        (1, -9, 20), (1, -10, 16), (1, 5, 4), (1, 3, -18),
        (2, -11, 12), (2, -13, 20), (16, -48, 35), (8, -16, 5),
        (10**30, -10**30, 1), (1, -10**30, 10**30),
    )
    for op in OPS:
        for a, b, c in patterns:
            for sign in (-1, 1):
                branch = ("if", op, sign*a, sign*b, sign*c, ("*", -3, "x"), ("+", 7, "x"))
                for n in (0, 1, 5, 17):
                    check(n, branch)

    rng = Random(3491)
    for _ in range(160):
        def choose(yes, no):
            a, b, c = rng.choice(patterns)
            if rng.randrange(2):
                a = rng.choice((-3, -1, 0, 1, 2))
                b = rng.randint(-80, 60)
                c = rng.randint(-180, 180)
            return ("if", rng.choice(OPS), a, b, c, yes, no)

        left = choose(power(("-", "x", 7), 4), choose(-12, "x"))
        right = choose(choose(power("x", 4), 6), ("-", 3, "x"))
        extra = choose(0, ("*", "x", -1_000_000))
        tree = ("-", ("*", ("+", left, extra), right), choose(right, left))
        check(rng.randrange(2, 46), tree)

    # Twenty-four conditional leaves and 23 addition nodes exhaust 95 nodes.
    parts = [("if", "==", 1, -2*i, i*i - 1, i, -i) for i in range(24)]
    while len(parts) > 1:
        parts = [("+", p, q) for p, q in zip(parts[::2], parts[1::2])] + parts[len(parts)//2*2:]
    check(31, parts[0])
    spike = ("if", "!=", 1, -10, 25, 0, power("x", 8))
    check(24, ("-", spike, spike))
    for op in OPS:
        # Clipping can put either exact root on a new endpoint.
        inner = ("if", op, -1, 13, -36, power("x", 6), -2)
        for first, stop in ((4, 10), (5, 10), (4, 9), (5, 9), (10, 19), (2, 4)):
            nested = ("if", ">=", 0, 1, -first, inner, 13)
            check(stop, nested)


def large():
    n = 10**15
    # The binomial expansion of (x+1)^(d+1) - x^(d+1) telescopes.
    sums = [n]
    for d in range(1, 9):
        lower = sum(comb(d + 1, j) * sums[j] for j in range(d))
        sums.append((n ** (d + 1) - lower) // (d + 1))
        check(n, power("x", d), sums[-1])

    falling = "x"
    for i in range(1, 8):
        falling = ("*", falling, ("-", "x", i))
    lo, hi = n - 200, n - 33
    band = ("if", "<=", 1, -lo-hi, lo*hi, falling, -11)
    expected = 40320 * (comb(hi + 1, 9) - comb(lo, 9))
    check(n - 1, band, expected - 11 * (n - 1 - (hi - lo + 1)))

    # Two adjacent exact roots. A second condition distinguishes them.
    r, s = n - 5, n - 4
    pair = ("if", "==", -1, r+s, -r*s, "x", 0)
    mask = ("if", "!=", 0, 1, -s, "x", -3)
    check(n - 2, ("*", pair, mask), r*r - 3*s)
    check(n - 4, pair, r)
    check(n - 5, pair, 0)

    r = n - 11
    point = ("if", "<=", 1, -2*r, r*r, power(("+", "x", 1), 8), -3)
    check(n - 3, point, (r + 1)**8 - 3 * (n - 4))
    fractional = ("if", "==", 2, -2*r-3, 3*r, -7, 0)
    check(n - 6, fractional, -7)

    # The two roots are k+1/4 and k+3/4, so the open band is empty.
    k = n // 10
    gap = ("if", "<", 16, -32*k-16, 16*k*k+16*k+3, 5, -2)
    check(n - 7, gap, -2 * (n - 7))

    # Only the overlap [a,b] contributes. The upper threshold is slightly
    # above b, closer than a floating-point unit at this magnitude.
    a, b = n // 3, n // 2
    after = ("if", ">", 0, 1, 1-a, "x", 0)
    before = ("if", ">=", 0, -n, n*b+1, 1, 0)
    check(n - 8, ("*", after, before), (a+b) * (b-a+1) // 2)

    # Check both sides of a huge integer crossing without a prefix loop.
    pivot = n - 20
    for op in OPS:
        test = ("if", op, 1, 1 - 2*pivot, pivot*(pivot - 1), power("x", 8), -1)
        for k in range(pivot - 2, pivot + 2):
            assert solve(k + 1, test) - solve(k, test) == literal(test, k)


if __name__ == "__main__":
    small()
    large()
