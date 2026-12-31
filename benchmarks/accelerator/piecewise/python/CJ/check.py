"""Deterministic checks against direct interpretation and independent identities."""

from math import comb, factorial
import operator
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


COMPARE = {
    "<": operator.lt, "<=": operator.le, "==": operator.eq,
    "!=": operator.ne, ">=": operator.ge, ">": operator.gt,
}
ARITH = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def literal(tree, x):
    if type(tree) is int:
        return tree
    if tree == "x":
        return x
    if tree[0] == "if":
        _, relation, a, b, c, yes, no = tree
        value = a * x ** 2 + b * x + c
        return literal(yes if COMPARE[relation](value, 0) else no, x)
    op, left, right = tree
    return ARITH[op](literal(left, x), literal(right, x))


def size(tree):
    if type(tree) is int:
        assert abs(tree) <= 10**6
        return 1, 1, 0
    if tree == "x":
        return 1, 1, 1
    assert type(tree) is tuple
    if tree[0] == "if":
        assert len(tree) == 7 and tree[1] in COMPARE
        assert all(type(v) is int and abs(v) <= 10**30 for v in tree[2:5])
    else:
        assert len(tree) == 3 and tree[0] in ARITH
    nl, hl, dl = size(tree[-2])
    nr, hr, dr = size(tree[-1])
    degree = dl + dr if tree[0] == "*" else max(dl, dr)
    return 1 + nl + nr, 1 + max(hl, hr), degree


def verify(n, tree, expected):
    nodes, depth, degree = size(tree)
    assert nodes <= 95 and depth <= 24 and degree <= 8
    assert type(n) is int and 0 <= n <= 10**15
    got = solve(n, tree)
    assert type(got) is int and got == expected, (n, tree, expected, got)


def product(*terms):
    acc = terms[0]
    for term in terms[1:]:
        acc = ("*", acc, term)
    return acc


def small():
    big = 10**30
    tests = (
        (0, 0, 0), (0, 0, big), (0, 0, -big),
        (0, -3, 8), (0, 4, -16), (0, -1, 0), (0, 1, -17),
        (0, big, -big), (0, -big, big - 1),
        (1, 0, 0), (-1, 0, -1), (1, -6, 9), (-1, 6, -9),
        (1, -7, 12), (1, -8, 12), (-1, 8, -12), (1, -3, -4),
        (2, -5, 2), (-2, 5, -2), (4, -12, 9), (6, -6, 1),
        (-1, 0, 26), (1, 0, -24), (1, -31, 240), (1, -33, 272),
        (big, -big, -1), (-big, big, 1), (big, -big, 0),
        (big // 2, -big, big // 2 - 1),
    )
    for relation in COMPARE:
        for a, b, c in tests:
            tree = ("if", relation, a, b, c, ("-", 4, ("*", 5, "x")), 11)
            for n in (0, 1, 2, 3, 17, 20):
                yield n, tree

    rng = Random(92753)

    def select(yes, no):
        p, q = rng.randrange(-3, 29), rng.randrange(-3, 29)
        a = rng.choice((-5, -1, 1, 3))
        c = a * p * q + rng.choice((0, 0, 0, -1, 1))
        return ("if", rng.choice(tuple(COMPARE)), a, -a * (p + q), c, yes, no)

    # Every changing factor has degree at most one. Products may reach eight.
    for _ in range(192):
        factors = []
        for _ in range(rng.randrange(2, 9)):
            branch = rng.choice((0, 1, -3, "x", ("-", 7, "x")))
            factors.append(select(select("x", branch), ("+", "x", -8)))
        yield rng.randrange(3, 39), product(*factors)
    spike = ("if", "==", 1, -18, 81, ("*", "x", "x"), -1)
    yield 48, ("*", ("-", spike, spike), product(*(["x"] * 6)))
    yield 48, ("-", spike, spike)
    yield 48, ("*", 0, spike)
    yield 48, ("*", spike, 0)
    yield 48, ("-", ("*", 123, spike), ("*", spike, 123))
    yield 40, ("*", ("if", "<", 0, 0, 0, "x", 0), spike)
    yield 40, ("*", spike, ("if", "<", 0, 0, 0, "x", 0))
    yield 12, ("if", "<", 0, 1, -10, ("*", 2, "x"), 25)
    yield 12, "x"
    yield 18, -10**6
    chain = ("+", ("*", "x", -2), ("-", "x", 1))
    for i in range(20):
        chain = ("if", "!=", 0, 1, -i, chain, -i)
    largest = ("*", chain, chain)
    assert size(largest) == (95, 24, 2)
    yield 37, largest


def analytic():
    n = 10**15
    eighth = product(*(["x"] * 8))
    shifted = product(*([("+", "x", 1)] * 8))
    # Telescoping and a sum of falling factorials.
    yield n, ("-", shifted, eighth), n**8
    l, r = n // 3, n - 3
    falling = product(*[("-", "x", i) for i in range(8)])
    window = ("if", "<=", 1, -l - r, l * r, 1, 0)
    yield n, ("*", window, falling), factorial(8) * (comb(r + 1, 9) - comb(l, 9))
    # Two adjacent roots right at the end of the domain.
    p, q = n - 2, n - 1
    pair = ("if", "==", -1, p + q, -p * q, eighth, -1)
    yield n, pair, p**8 + q**8 - (n - 2)
    # Intersect two half-lines leaving exactly one index.
    lower = ("if", ">=", 0, 1, -p, ("*", 9, "x"), 0)
    upper = ("if", "<", 0, n, -n * p - 1, -11, 0)
    yield n, ("*", lower, upper), -99 * p
    k = 10**29
    tiny = ("if", ">", -k, 2 * k, 1 - k, 81, -16)
    yield n - 1, tiny, 97 - 16 * (n - 1)
    m = n // 9
    # The roots m +/- 1/2 cannot be attained at an integer.
    halves = ("if", "!=", 4, -8 * m, 4 * m * m - 1, "x", -10)
    yield n, halves, n * (n - 1) // 2
    # sqrt(p^2 - 1) lies just below p.
    cut = ("if", "<=", 1, 0, 1 - p * p, "x", 0)
    yield n, cut, p * (p - 1) // 2
    # A strict test with a negative leading term excludes both boundaries.
    outside = ("if", "<", -1, l + r, -l * r, -7, 3)
    yield n, outside, -7 * n + 10 * (r - l + 1)


def main():
    count = 0
    for n, tree in small():
        verify(n, tree, sum(literal(tree, x) for x in range(n)))
        count += 1
    assert count >= 370
    large = 0
    for n, tree, expected in analytic():
        verify(n, tree, expected)
        large += 1
    assert large >= 5
    # Use a known zero prefix to compare tiny tails at huge offsets directly.
    n = 10**15
    m = n - 16
    tail = 0
    for relation in COMPARE:
        for delta in (-2, -1, 0, 1, 2):
            gate = ("if", relation, 1, -2 * m, m * m + delta, -5, "x")
            tree = ("*", gate, ("if", ">=", 0, 1, 32 - n, "x", 0))
            verify(n, tree, sum(literal(tree, x) for x in range(n - 32, n)))
            tail += 1
    print(f"Passed {count} small cases, {large} analytic cases and {tail} large tails")


if __name__ == "__main__":
    main()
