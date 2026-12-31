"""Independent checks for the exact boundary sweep."""

from itertools import product
from math import comb
import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


REL = {"<": operator.lt, "<=": operator.le, ">": operator.gt,
       ">=": operator.ge, "==": operator.eq, "!=": operator.ne}
BINARY = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def literal(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, test, a, b, c, yes, no = node
        selected = yes if REL[test](a * x * x + b * x + c, 0) else no
        return literal(selected, x)
    op, p, q = node
    return BINARY[op](literal(p, x), literal(q, x))


def dimensions(node):
    if type(node) is int:
        assert abs(node) <= 10**6
        return 1, 1, 0
    if node == "x":
        return 1, 1, 1
    if node[0] == "if":
        _, test, a, b, c, left, right = node
        assert test in REL and max(abs(a), abs(b), abs(c)) <= 10**30
    else:
        _, left, right = node
    p, h, d = dimensions(left)
    q, k, e = dimensions(right)
    return 1 + p + q, 1 + max(h, k), d + e if node[0] == "*" else max(d, e)


def check(n, node, expected):
    count, height, degree = dimensions(node)
    assert 0 <= n <= 10**15 and count <= 95 and height <= 24 and degree <= 8
    actual = solve(n, node)
    assert type(actual) is int and actual == expected, (n, node, actual, expected)


def power(k):
    p = 1
    for _ in range(k):
        p = ("*", "x", p)
    return p


def chain(offset, length):
    # Each guard masks its descendants at two distinct positions.
    p = "x"
    for i in range(length):
        a, b = i + offset, 61 - i
        p = ("if", "!=", 1, -a - b, a * b, p, i - 7)
    return p


def small_cases():
    cost = ("-", ("*", -5, "x"), 11)
    for test, a, b, c in product(REL, (-2, 0, 3), range(-4, 5), range(-3, 4)):
        yield 11, ("if", test, a, b, c, cost, 9)

    # Changes inside hidden branches must be seen when those branches open.
    gate = ("if", ">=", 0, 1, -9, ("if", "<", 0, 1, -3, 2, 37), -8)
    spike = ("if", "==", 1, -18, 81, ("+", 11, "x"), 0)
    joint = ("if", "<", 0, 1, -9, ("if", "<", 0, -1, 8, 55, cost),
             ("if", ">", 0, 1, -8, 21, 0))
    eighth = ("*", power(4), ("-", power(4), 11))
    full = ("*", ("+", chain(0, 11), chain(3, 11)),
            ("-", chain(7, 11), chain(1, 11)))
    deep = chain(0, 23)
    assert dimensions(full)[0] == 95 and dimensions(deep)[1] == 24
    for n in (0, 1, 2, 3, 8, 9, 10, 11, 16, 21, 62, 80):
        for tree in (0, -1000000, "x", spike, gate, joint, full, deep, eighth,
                     ("*", ("+", gate, spike), ("-", joint, spike)),
                     ("-", eighth, eighth), ("-", 3, ("*", -2, "x")),
                     ("*", 0, gate), ("+", -8, ("-", cost, power(2)))):
            yield n, tree
        for test in REL:
            one = ("if", test, -1, 16, -60, ("+", 1, power(2)), -13)
            two = ("if", test, 1, -20, 84, power(6), ("-", 7, "x"))
            yield n, ("*", one, two)
            yield n, ("if", test, 2, -17, 8, one, two)
            yield n, ("if", test, -9, 30, -25, cost, joint)
            yield n, ("if", test, 4, -28, 48, 91, -8)

    # Every change below can affect multiple factors at one boundary.
    # The products have dense coefficients of both signs through degree eight.
    for test in REL:
        p = ("if", test, 1, -17, 60, ("+", ("*", 3, "x"), 5), ("-", 4, "x"))
        q = ("if", test, -1, 16, -55, ("-", ("*", -2, "x"), 1), ("+", 7, "x"))
        u = ("*", ("*", p, p), ("*", q, q))
        v = ("*", ("*", p, q), ("*", q, q))
        for n in (1, 5, 6, 12, 13, 23):
            yield n, ("*", u, v)
            yield n, ("*", ("-", u, v), ("+", p, "x"))
            yield n, ("if", test, 1, -17, 60, cost, cost)


def power_sums(n):
    # Sum the binomial expansion of (x+1)**(k+1) - x**(k+1) and isolate x**k.
    sums = []
    for k in range(9):
        rest = sum(comb(k + 1, j) * sums[j] for j in range(k))
        sums.append((n**(k + 1) - rest) // (k + 1))
    return sums


def analytic(n):
    left, right = n // 7, n - 7
    all_sums = power_sums(n)
    before = power_sums(left)
    through = power_sums(right + 1)
    for k in range(9):
        yield power(k), all_sums[k]
        region = ("if", "<=", 1, -left - right, left * right, power(k), 0)
        yield region, through[k] - before[k]

    # Two separated roots, two adjacent roots and one double root.
    yield ("if", "!=", -1, left + right, -left * right, 0, "x"), left + right
    yield ("if", "==", 1, -2 * left - 1, left * (left + 1), 1, 0), 2
    yield ("if", ">=", -1, 2 * right, -(right**2), power(8), -1), right**8 - n + 1

    # A linear threshold displaced from an integer by 10**-15.
    scale = 10**15
    yield ("if", ">", 0, scale, -right * scale - 1, 9, 0), (n - right - 1) * 9
    yield ("if", "==", 2, -2 * right - 1, right, 71, 0), 71
    yield ("if", "<", 10**30, -(10**30), 1, -5, 8), 8 * n

    # Simultaneous changes at left cancel. The remaining overlap ends at right.
    low = ("if", ">=", 0, 1, -left, 7, 3)
    high = ("if", "<", 0, 1, -left, 7, 3)
    limit = ("if", "<", 0, 1, -right, "x", 0)
    yield ("*", ("*", low, high), limit), 21 * right * (right - 1) // 2
    yield ("if", "==", 0, 0, 0, ("-", 0, power(7)), 1), -all_sums[7]


if __name__ == "__main__":
    short = large = 0
    for n, expr in small_cases():
        check(n, expr, sum(literal(expr, x) for x in range(n)))
        short += 1
    for n in (10**15 - 41, 10**15 - 1, 10**15):
        for expr, answer in analytic(n):
            check(n, expr, answer)
            large += 1
    assert short >= 370 and large >= 5
    print("Verified", short, "small cases and", large, "analytic cases")
