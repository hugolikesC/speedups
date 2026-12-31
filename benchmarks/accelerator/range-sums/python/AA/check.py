"""Verify exact nested sums by enumeration, identities and closed forms."""

import sys
from math import comb, factorial
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import _power_rows, solve


class TooWide(Exception):
    """The literal oracle would exceed its prefix budget."""


def literal(bounds, expr):
    prefix = []
    remaining = 640

    def value(node):
        if type(node) is int:
            return node
        if node[0] == "var":
            return prefix[node[1]]
        op, a, b = node
        if op == "+":
            return value(a) + value(b)
        if op == "-":
            return value(a) - value(b)
        return value(a) * value(b)

    def visit(i):
        nonlocal remaining
        if i == len(bounds):
            return value(expr)
        row = bounds[i]
        stop = row[0] + sum(prefix[j] * row[j + 1] for j in range(i))
        if stop > remaining:
            raise TooWide
        remaining -= stop
        total = 0
        for x in range(stop):
            prefix.append(x)
            total += visit(i + 1)
            prefix.pop()
        return total

    return visit(0)


def shape(expr, d):
    if type(expr) is int:
        assert abs(expr) <= 1000000
        return 1, 1, 0
    if expr[0] == "var":
        assert 0 <= expr[1] < d
        return 1, 1, 1
    op, a, b = expr
    assert op in ("+", "-", "*")
    n, h, r = shape(a, d)
    m, g, s = shape(b, d)
    return n + m + 1, max(h, g) + 1, r + s if op == "*" else max(r, s)


def check(bounds, expr, expected=None):
    d = len(bounds)
    assert 1 <= d <= 5
    for i, row in enumerate(bounds):
        assert len(row) == i + 1 and 0 <= row[0] <= 10**15
        assert all(0 <= x <= 8 for x in row[1:])
    nodes, depth, degree = shape(expr, d)
    assert nodes <= 63 and depth <= 24 and degree + d <= 10
    if expected is None:
        expected = literal(bounds, expr)
    actual = solve(bounds, expr)
    assert type(actual) is int and actual == expected, (bounds, expr, expected, actual)


def verify_power_rows():
    # Each numerator vanishes at zero. Its forward difference must equal
    # denominator * n**k as a polynomial, coefficient by coefficient.
    rows = _power_rows()
    assert len(rows) == 10
    for k, (denominator, coeffs) in enumerate(rows):
        assert len(coeffs) == k + 1 and denominator > 0
        for j in range(k + 1):
            c = sum(comb(p, j) * coeffs[p - 1] for p in range(j + 1, k + 2))
            assert c == (denominator if j == k else 0)


def times(factors):
    result = factors[0]
    for factor in factors[1:]:
        result = ("*", result, factor)
    return result


def endpoints():
    x, y, z, w, v = (("var", i) for i in range(5))
    for k in range(10):
        for n in (0, 1, 2, 9):
            check(((n,),), times([x] * k) if k else 1)
    for k in range(9):
        for inner in ((0, 1), (1, 1), (2, 1), (0, 7), (3, 8), (4, 0)):
            check(((5,), inner), times([y] * k) if k else -3)

    # All 63 nodes, with dense cross terms and repeated positions.
    base = ("+", ("-", ("+", x, y), ("*", -1, z)), ("+", w, v))
    full = ("+", times([base] * 5), ("*", v, -7))
    assert shape(full, 5)[0] == 63
    check(((3,), (1, 1), (2, 0, 1), (1, 1, 0, 0), (0, 1, 0, 0, 1)), full)
    deep = x
    for a in range(23):
        deep = ("-", a, deep)
    assert shape(deep, 1)[1] == 24
    check(((7,),), deep)
    check(((5,), (1, 2)), ("-", ("*", x, y), ("*", y, x)))
    check(((2,), (2, 1), (0, 0, 0)), -42)


def random_checks():
    rnd = Random(87113)

    def tree(d, degree, depth):
        if depth == 0 or rnd.randrange(5) == 0:
            if degree and rnd.randrange(4):
                return ("var", rnd.randrange(d))
            return rnd.randint(-6, 6)
        op = rnd.choice(("+", "-", "*", "*"))
        a = b = degree
        if op == "*":
            a = rnd.randint(0, degree)
            b = degree - a
        return op, tree(d, a, depth - 1), tree(d, b, depth - 1)

    verified = [0] * 5
    for trial in range(900):
        d = 1 + trial % 5
        bounds = []
        for i in range(d):
            constant = rnd.randint(1, 4)
            if trial % 13 == 0 or (i and rnd.randrange(4) == 0):
                constant = 0
            if trial % 7 == 0:
                weights = (0,) * i
            else:
                weights = tuple(rnd.choice((0, 0, 0, 1, 1, 2, 3, 8)) for _ in range(i))
            bounds.append((constant,) + weights)
        expr = tree(d, 10 - d, 4)
        if trial % 17 == 0:
            expr = ("-", expr, expr)
        try:
            check(tuple(bounds), expr)
        except TooWide:
            continue
        verified[d - 1] += 1
    assert sum(verified) >= 540 and min(verified) >= 36, verified


def huge_checks():
    n = 10**15
    x, y, z, w, v = (("var", i) for i in range(5))

    # Choose the largest element, then order nine smaller ones.
    check(((n,),), times([("-", x, j) for j in range(9)]), factorial(9) * comb(n, 10))

    # Five strictly descending positions followed by five ordered choices
    # below the smallest of those positions.
    strict = ((n,), (0, 1), (0, 0, 1), (0, 0, 0, 1), (0, 0, 0, 0, 1))
    check(strict, times([("-", v, j) for j in range(5)]), factorial(5) * comb(n, 10))

    # Weakly descending positions are multisets. Reflection and reversal
    # pair their sums to 5*(n-1).
    weak = ((n,), (1, 1), (1, 0, 1), (1, 0, 0, 1), (1, 0, 0, 0, 1))
    total = ("+", ("+", x, y), ("+", z, ("+", w, v)))
    check(weak, ("*", -3, total), -15 * (n - 1) * comb(n + 4, 5) // 2)

    # Summing successive odd numbers squares the inner affine stop.
    m, c = n - 1, n - 13
    sx, sy = n * (n - 1) // 2, m * (m - 1) // 2
    xx = n * (n - 1) * (2 * n - 1) // 6
    yy = m * (m - 1) * (2 * m - 1) // 6
    expected = c * c * n * m + 4 * m * xx + 9 * n * yy
    expected += 4 * c * m * sx + 6 * c * n * sy + 12 * sx * sy
    check(((n,), (m, 0), (c, 2, 3)), ("+", ("*", 2, z), 1), expected)

    box = ((n,), (m, 0), (7, 0, 0), (n - 11, 0, 0, 0))
    diff = ("-", x, y)
    check(box, times([diff, diff, ("-", 3, ("*", 2, z))]),
          -21 * (n - 11) * (m * xx + n * yy - 2 * sx * sy))

    # The first position is always zero, so the third range is empty.
    check(((1,), (n, 0), (0, 8, 0), (n, 1, 2, 3)), -1000000, 0)


if __name__ == "__main__":
    verify_power_rows()
    endpoints()
    random_checks()
    huge_checks()
