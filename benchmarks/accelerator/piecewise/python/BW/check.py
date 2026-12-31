"""Literal cost checks, complete branch runs and analytic long sums."""

from itertools import groupby
from math import comb
from operator import eq, ge, gt, le, lt, ne
from pathlib import Path
from random import Random
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import _piece, solve


REL = {"<": lt, "<=": le, "==": eq, "!=": ne, ">=": ge, ">": gt}


def literal(tree, i):
    if type(tree) is int:
        return tree
    if tree == "x":
        return i
    if tree[0] == "if":
        _, op, a, b, c, yes, no = tree
        choose = REL[op](a * i * i + b * i + c, 0)
        return literal(yes if choose else no, i)
    op, left, right = tree
    a = literal(left, i)
    b = literal(right, i)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    assert op == "*"
    return a * b


def dimensions(tree):
    if type(tree) is int:
        assert abs(tree) <= 1000000
        return 0, 1, 1
    if tree == "x":
        return 1, 1, 1
    assert type(tree) is tuple
    if tree[0] == "if":
        _, op, a, b, c, left, right = tree
        assert op in REL
        assert all(type(v) is int and abs(v) <= 10**30 for v in (a, b, c))
    else:
        op, left, right = tree
        assert op in ("+", "-", "*")
    d, h, s = dimensions(left)
    e, k, u = dimensions(right)
    degree = d + e if tree[0] == "*" else max(d, e)
    return degree, max(h, k) + 1, s + u + 1


def verify(n, expr, expected):
    degree, depth, count = dimensions(expr)
    assert degree <= 8 and depth <= 24 and count <= 95
    assert type(n) is int and 0 <= n <= 10**15
    got = solve(n, expr)
    assert type(got) is int and got == expected, (n, expr, got, expected)


def chain(op, nodes):
    while len(nodes) > 1:
        joined = [(op, u, v) for u, v in zip(nodes[::2], nodes[1::2])]
        if len(nodes) & 1:
            joined.append(nodes[-1])
        nodes = joined
    return nodes[0]


def power(base, degree):
    return chain("*", [base] * degree) if degree else 1


def random_tree(rng, depth, budget):
    if depth == 0 or rng.randrange(9) == 0:
        if budget and rng.randrange(2):
            return "x"
        return rng.choice((-1000000, -3, -1, 0, 1, 7, 1000000))
    op = rng.choice(("+", "-", "*", "if", "if"))
    dl = rng.randint(0, budget) if op == "*" else budget
    dr = budget - dl if op == "*" else budget
    left = random_tree(rng, depth - 1, dl)
    right = random_tree(rng, depth - 1, dr)
    if op != "if":
        return op, left, right
    a = rng.randint(-5, 5)
    slope = rng.randint(-12, 12)
    bias = rng.randint(-9, 9)
    center = rng.randint(-5, 37)
    # Translate a small polynomial to a random position.
    b = slope - 2 * a * center
    c = a * center * center - slope * center + bias
    return "if", rng.choice(tuple(REL)), a, b, c, left, right


def short_cases():
    # Check the length of each individual run as well as its eventual sum.
    polynomials = (
        (0, 0, 0), (0, 0, 8), (0, 0, -8), (0, 7, -14), (0, -3, 19),
        (1, -1, 0), (-1, 1, 0), (1, -14, 49), (-1, 14, -49),
        (1, -13, 42), (-1, 13, -42), (1, -12, 20), (1, -12, 37),
        (2, -15, 7), (-2, 15, -7), (1, 7, 6), (3, -7, -12),
        (10**30, -(10**30), 1), (-10**30, 10**30, -1),
        (10**25, -9 * 10**25, 20 * 10**25 - 1),
    )
    for test in REL:
        for a, b, c in polynomials:
            tree = ("if", test, a, b, c, -3, 7)
            runs = groupby(literal(tree, i) for i in range(30))
            start = 0
            for value, group in runs:
                count = len(tuple(group))
                assert _piece(tree, start, 30 - start) == (value, 0, 0, 0, count)
                start += count
            for n in (0, 1, 2, 7, 30):
                yield n, tree

    # Every degree on narrow intervals at a positive origin. Some pieces
    # have fewer integer points than the usual interpolation sample count.
    for degree in range(9):
        p = power(("-", "x", 9), degree)
        for width in range(1, 12):
            end = 5 + width
            yield 25, ("if", "<", 1, -5 - end, 5 * end, p, -8)
        yield 31, ("-", p, p)
        yield 43, ("*", p, ("if", "==", 1, -27, 170, -2, 1))

    for op in REL:
        for other in REL:
            a = ("if", op, 1, -21, 80, "x", ("-", 1, "x"))
            b = ("if", other, -1, 24, -135, ("*", "x", "x"), -5)
            yield 27, ("*", a, b)

    # A zero factor hides some branch transitions but must expose later
    # ones once it becomes nonzero. Check both operand orders.
    mask = ("if", "<=", 1, -30, 200, 1, 0)
    weight = ("if", "==", 1, -17, 42, -12, power(("-", 19, "x"), 8))
    yield 33, ("*", mask, weight)
    yield 33, ("*", weight, mask)

    nested = "x"
    for i in range(23):
        nested = ("if", "!=", 0, -1, i, nested, -i)
    yield 26, nested
    rng = Random(772043)
    for _ in range(240):
        yield rng.randint(0, 42), random_tree(rng, 5, 8)


def large_cases():
    n = 10**15
    k = n // 3
    # Eight rising factors equal 8! times C(x+8,8).
    rising = chain("*", [("+", "x", i) for i in range(1, 9)])
    yield (n, ("if", ">=", 0, 1, -k, rising, -15),
           40320 * (comb(n + 8, 9) - comb(k + 8, 9)) - 15 * k)

    # A telescope over a clipped interval with cancellation of degree eight.
    a, b = k - 10, n - 17
    delta = ("-", power(("+", "x", 3), 8), power(("+", "x", 2), 8))
    yield n - 1, ("if", "<=", 1, -a - b, a * b, delta, 0), (b + 3)**8 - (a + 2)**8

    # One nonintegral root and one isolated integer spike.
    c = n - 3
    spike = ("if", "==", -2, 2 * c + 1, -c, ("*", -17, power("x", 8)), "x")
    yield n, spike, n * (n - 1) // 2 - c - 17 * c**8

    # Two consecutive zeros must remain in the same equality branch.
    u, v = n - 5, n - 4
    adjacent = ("if", "!=", 1, -u - v, u * v, 4, power("x", 8))
    yield n - 2, adjacent, 4 * (n - 4) + u**8 + v**8

    # Product of two gates survives only on their overlap.
    a, b, c, d = 3, n // 4, n // 2, n - 8
    left = ("if", "<=", 1, -a - c, a * c, ("-", ("*", 3, "x"), 2), 0)
    right = ("if", ">=", -1, b + d, -b * d, ("+", "x", 4), 0)
    count = c - b + 1
    first = count * (b + c) // 2
    second = 2 * (comb(c + 1, 3) - comb(b, 3)) + first
    yield n, ("*", left, right), 3 * second + 10 * first - 8 * count

    # n*(x+1)*(x-r)-1 is negative through r and positive thereafter.
    r = n - 7
    yield (n, ("if", "<", n, n * (1 - r), -n * r - 1, 5, -12),
           5 * (r + 1) - 12 * (n - r - 1))

    # Odd powers sum to zero on a symmetric integer interval.
    center = ("*", 500000, ("*", 1000000, 1000))
    shifted = ("+", ("-", "x", center), 1)
    yield n - 1, power(shifted, 7), 0

    # A maximum-size tree. Each of the 24 tests changes once.
    ends = [10**13 * i for i in range(1, 25)]
    terms = [("if", "<", 0, 1, -end, 1, -1) for end in ends]
    yield n, chain("+", terms), 2 * sum(ends) - len(ends) * n

    # Check each high-degree residual on an interval beginning far from
    # zero. The sum of its falling factorial is known by the hockey stick
    # identity, independently of any moment formulas in the solver.
    factorial = 1
    for degree in range(1, 9):
        factorial *= degree
        falling = chain("*", [("-", "x", i) for i in range(degree)])
        if degree >= 3:
            total = factorial * (comb(n, degree + 1) - comb(k, degree + 1))
            yield n, ("if", ">=", 0, 1, -k, falling, 0), total


if __name__ == "__main__":
    small = large = 0
    for n, expr in short_cases():
        assert n <= 43
        verify(n, expr, sum(literal(expr, x) for x in range(n)))
        small += 1
    for n, expr, expected in large_cases():
        verify(n, expr, expected)
        large += 1
    print(f"Passed {small} direct comparisons and {large} large analytic checks")
