"""Compare event propagation with pointwise decisions and closed counts."""

from math import comb
from operator import eq, ge, gt, le, lt, ne
from pathlib import Path
from random import Random
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import _switches, solve


TEST = {"<": lt, "<=": le, ">": gt, ">=": ge, "==": eq, "!=": ne}


def point(tree, x):
    if type(tree) is int:
        return tree
    if tree == "x":
        return x
    if tree[0] == "if":
        _, op, a, b, c, yes, no = tree
        match = TEST[op](a * x * x + b * x + c, 0)
        return point(yes if match else no, x)
    op, left, right = tree
    a, b = point(left, x), point(right, x)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    assert op == "*"
    return a * b


def dimensions(tree):
    if type(tree) is int:
        assert abs(tree) <= 10**6
        return 1, 1, 0
    if tree == "x":
        return 1, 1, 1
    if tree[0] == "if":
        assert tree[1] in TEST and len(tree) == 7
        assert all(type(v) is int and abs(v) <= 10**30 for v in tree[2:5])
    else:
        assert len(tree) == 3 and tree[0] in ("+", "-", "*")
    la, ha, da = dimensions(tree[-2])
    lb, hb, db = dimensions(tree[-1])
    return 1 + la + lb, 1 + max(ha, hb), da + db if tree[0] == "*" else max(da, db)


def check(n, tree, expected=None):
    size, height, degree = dimensions(tree)
    assert 0 <= n <= 10**15 and size <= 95 and height <= 24 and degree <= 8
    if expected is None:
        assert n <= 64
        expected = sum(point(tree, x) for x in range(n))
    answer = solve(n, tree)
    assert type(answer) is int and answer == expected, (n, tree, answer, expected)


def product(factors):
    iterator = iter(factors)
    value = next(iterator)
    for factor in iterator:
        value = ("*", value, factor)
    return value


def generated(rng, level, degree):
    if not level or rng.randrange(8) == 0:
        return "x" if degree and rng.randrange(2) else rng.choice((-10**6, -9, 0, 5, 10**6))
    op = rng.choice(("+", "-", "*", "if", "if"))
    dl = rng.randint(0, degree) if op == "*" else degree
    dr = degree - dl if op == "*" else degree
    lhs = generated(rng, level - 1, dl)
    rhs = generated(rng, level - 1, dr)
    if op != "if":
        return op, lhs, rhs
    a, b = rng.randint(-3, 22), rng.randint(-3, 22)
    coefficients = rng.choice((
        (1, -a-b, a*b), (-2, 2*(a+b), -2*a*b), (0, -1, a),
        (rng.randint(-3, 3), rng.randint(-12, 12), rng.randint(-60, 60)),
    ))
    return "if", rng.choice(tuple(TEST)), *coefficients, lhs, rhs


def small():
    shapes = (
        (0, 0, 0), (0, 0, -3), (0, 0, 4), (0, 3, -8), (0, -5, 15),
        (0, -2, 5), (1, 0, 0), (-1, 0, 0), (1, -1, 0), (1, -9, 20),
        (-2, 10, -12), (2, -5, 2), (1, -8, 16), (1, 0, 3), (-1, -4, -4),
        (4, -24, 35), (-16, 80, -99), (1, -10**30, 10**30),
    )
    high = product([("-", 2, "x")] * 8)
    for op in TEST:
        for a, b, c in shapes:
            # Comparing the whole truth sequence also catches changes that
            # happen to leave a particular aggregate unchanged.
            truth, positions = _switches(op, a, b, c, 19)
            for x in range(19):
                if positions.count(x) % 2:
                    truth = not truth
                assert truth == TEST[op](a*x*x + b*x + c, 0)
            tree = ("if", op, a, b, c, high, ("-", "x", 12))
            for n in (0, 1, 2, 5, 13):
                check(n, tree)

    rng = Random(835)
    for _ in range(200):
        check(rng.randrange(1, 42), generated(rng, 5, 8))

    # An inactive child changes before, at or after its parent switches.
    for at in range(2, 12):
        left = ("if", "<", 0, 1, -6, "x", 99)
        right = ("if", ">=", 0, 1, -at, ("+", 0, "x"), -7)
        choice = ("if", "<", 0, 1, -6, left, right)
        check(21, choice)
        check(21, ("-", ("*", choice, choice), ("*", "x", "x")))
    for a in range(7):
        for b in range(a, 7):
            check(20, ("if", "<=", 1, -a-b, a*b, ("*", "x", "x"), -5))

    deep = 11
    for k in range(23):
        deep = ("if", "==", 0, 1, -k, -k, deep)
    check(48, deep)


def large():
    n = 10**15
    eighth = product(["x"] * 8)
    next_eighth = product([("+", "x", 1)] * 8)
    check(n, ("-", next_eighth, eighth), n**8)

    # Falling factorials count ordered distinct marks. Choose eight marks
    # and one larger index, then order the marks.
    falling = product(("-", "x", j) for j in range(8))
    check(n - 1, falling, 40320 * comb(n - 1, 9))
    lo, hi = n // 5, n - 35
    window = ("if", ">=", -1, lo+hi, -lo*hi, falling, -7)
    count = 40320 * (comb(hi + 1, 9) - comb(lo, 9))
    check(n - 2, window, count - 7 * (n - 2 - (hi - lo + 1)))

    # Equality holds on two adjacent integers. The second factor changes
    # exactly where one equality singleton ends and the other starts.
    a, b = n - 12, n - 11
    pair = ("if", "==", 1, -a-b, a*b, eighth, 0)
    sign = ("if", "<", 0, 1, -b, 1, -1)
    check(n - 3, ("*", pair, sign), a**8 - b**8)

    # Two thresholds separated by 1/n isolate one index.
    m = n - 44
    above = ("if", ">=", 0, n, -n*m, "x", 0)
    below = ("if", "<", 0, n, -n*m-1, "x", 0)
    check(n - 4, ("*", below, above), m*m)

    scale = 10**28
    needle = ("if", ">", -scale, 14*scale, 1-49*scale, -11, 3)
    check(n - 5, needle, 3*(n-6) - 11)

    # Switching the operands reverses the sign of a telescoping sum.
    up = ("if", "<=", 1, -lo-hi, lo*hi, next_eighth, eighth)
    down = ("if", "<=", 1, -lo-hi, lo*hi, eighth, next_eighth)
    check(n - 6, ("-", up, down), 2*((hi+1)**8 - lo**8) - (n-6)**8)
    # These simultaneous changes leave the total polynomial unchanged.
    cancelled = ("if", "!=", 1, -lo-hi, lo*hi, 7, -3)
    complement = ("if", "==", 1, -lo-hi, lo*hi, 7, -3)
    check(n - 7, ("+", cancelled, complement), 4*(n-7))

    # The 24 singletons yield 95 nodes. Every position contributes once.
    parts = [("if", "==", 0, 1, -(m+i), i+1, 0) for i in range(24)]
    while len(parts) > 1:
        p, q = parts.pop(0), parts.pop(0)
        parts.append(("+", p, q))
    check(n - 8, parts[0], 300)


if __name__ == "__main__":
    small()
    large()
