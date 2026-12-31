"""Small literal comparisons and large totals with independently known sums."""

from itertools import product
from math import comb
import operator
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


COMPARE = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
           "!=": operator.ne, ">=": operator.ge, ">": operator.gt}
BINARY = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def literal(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, relation, a, b, c, yes, no = node
        holds = COMPARE[relation](a * x * x + b * x + c, 0)
        return literal(yes if holds else no, x)
    op, left, right = node
    return BINARY[op](literal(left, x), literal(right, x))


def dimensions(node):
    if type(node) is int:
        assert abs(node) <= 1000000
        return 1, 1, 0
    if node == "x":
        return 1, 1, 1
    assert type(node) is tuple
    if node[0] == "if":
        _, op, a, b, c, yes, no = node
        assert op in COMPARE
        assert all(type(k) is int and abs(k) <= 10**30 for k in (a, b, c))
    else:
        assert node[0] in BINARY and len(node) == 3
    n1, h1, d1 = dimensions(node[-2])
    n2, h2, d2 = dimensions(node[-1])
    degree = d1 + d2 if node[0] == "*" else max(d1, d2)
    return n1 + n2 + 1, max(h1, h2) + 1, degree


def verify(n, tree, known=None):
    size, height, degree = dimensions(tree)
    assert 0 <= n <= 10**15 and size <= 95 and height <= 24 and degree <= 8
    if known is None:
        assert n < 100
        known = sum(literal(tree, x) for x in range(n))
    got = solve(n, tree)
    assert type(got) is int and got == known, (n, tree, got, known)


def guard_grid():
    for relation, a, b, c in product(COMPARE, (-2, -1, 0, 1, 2),
                                     (-9, -4, 0, 4, 9), (-7, -1, 0, 2, 8)):
        verify(13, ("if", relation, a, b, c, ("+", "x", 11), ("-", -7, "x")))

    for relation in COMPARE:
        for n in (0, 1, 5, 6, 7, 11):
            # Very close roots around one integer, or between integers.
            left = ("if", relation, 100, -1000, 2499, -4, 5)
            right = ("if", relation, -100, 900, -2024, 31, "x")
            verify(n, ("-", left, right))


def mixed():
    rng = Random(4137)
    relations = tuple(COMPARE)

    def factor():
        i, j = rng.randrange(-3, 22), rng.randrange(-3, 22)
        a = rng.choice((-2, -1, 1, 3))
        shift = rng.choice((0, 0, 1, -1))
        left = rng.choice((("*", -3, "x"), ("+", "x", 1), 0, -1))
        right = rng.choice((("-", 4, "x"), "x", 0, 7))
        return ("if", rng.choice(relations), a, -a * (i + j), a * i * j + shift,
                left, right)

    for trial in range(120):
        u, v = factor(), factor()
        block = ("*", u, v)
        # The same subtrees can recur with different incoming end limits.
        op = rng.choice(("+", "-", "*"))
        side = (op, ("*", block, block), rng.choice((block, ("-", u, u))))
        if trial % 3 == 0 and op != "*":
            tree = ("*", side, side)
        else:
            tree = (rng.choice(("+", "-")), side, block)
        verify(rng.randrange(30), tree)

    nested = "x"
    for i in range(23):
        nested = ("if", "==", 1, -2 * i, i * i, i - 10, nested)
    verify(40, nested)
    zero = ("-", "x", "x")
    verify(17, ("*", zero, factor()))
    verify(17, ("*", factor(), zero))


def spans():
    # One shared guard appears after two different masks. At x=2 and x=10
    # only the second copy is used. The cached decision may expire there.
    shared = ("if", "<", 1, -12, 27, ("+", "x", 4), -9)
    mask = ("if", "==", 1, -12, 20, 0, 1)
    sign = ("if", "<", 0, 1, -6, 1, -1)
    tree = ("+", ("*", mask, shared), ("*", sign, shared))
    for n in range(17):
        verify(n, tree)

    # Exercise both sides of the switch from literal samples to differences.
    p = ("-", "x", 9)
    for d in range(2, 9):
        p = ("*", p, ("-", "x", 9))
        for width in (1, d, d + 1, d + 2, 20):
            verify(5 + width, ("if", "<", 0, 1, -5, -2, p))


def eighth(term):
    square = ("*", term, term)
    fourth = ("*", square, square)
    return "*", fourth, fourth


def large():
    n = 10**15
    lo, hi = 3 * n // 8, n - 4
    change = ("-", eighth(("+", "x", 7)), eighth(("+", "x", 6)))
    # The sum on [lo, hi) telescopes even though the input degree is eight.
    band = ("if", ">", 0, 2, 1 - 2 * lo, ("if", "<", 0, 1, -hi, change, 0), 0)
    verify(n, band, (hi + 6)**8 - (lo + 6)**8)

    spike = ("if", "!=", 1, -lo - hi, lo * hi, 0, eighth(("-", "x", 19)))
    verify(n - 1, spike, (lo - 19)**8 + (hi - 19)**8)

    # Adjacent roots each select a different arm of a nested comparison.
    i = n - 2
    last_two = ("if", "==", -1, 2 * i + 1, -i * (i + 1),
                ("if", "<", 0, 1, -i - 1, 7, -2), 0)
    verify(n, last_two, 5)

    # A double root halfway between integers cannot affect the sum.
    k = n // 3
    miss = ("if", "<=", 4, -8 * k - 4, (2 * k + 1)**2, -77, "x")
    verify(n, miss, n * (n - 1) // 2)

    narrow = ("if", ">=", -1, 2 * k, 2 - k * k, ("-", 11, ("*", 2, "x")), -3)
    verify(n, narrow, -3 * (n - 3) + 33 - 6 * k)

    # Two overlapping windows. The second is initially hidden by a zero.
    j = n // 2
    first = ("if", "<=", 1, -k - j, k * j, 2, 0)
    second = ("if", "<=", 1, -lo - hi, lo * hi, 3, 0)
    verify(n, ("*", first, second), 6 * (j - lo + 1))

    cap = 10**30
    signed = ("if", "<", -cap, cap, cap, 2, -1)
    verify(n, ("if", "==", 0, 0, 0, signed, -9), 2 * (n - 2) - 2)

    # Sum of eight falling factors by counting nine-element subsets.
    falling = "x"
    for offset in range(1, 8):
        falling = ("*", falling, ("-", "x", offset))
    verify(n, falling, 40320 * comb(n, 9))


def check():
    guard_grid()
    mixed()
    spans()
    large()


if __name__ == "__main__":
    check()
