"""Bounded exhaustive checks and independent identities for large ranges."""

import sys
from math import comb, factorial, prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import _basis, solve


def value(expr, point):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return point[expr[1]]
    op, a, b = expr
    x, y = value(a, point), value(b, point)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


class BudgetExceeded(Exception):
    pass


def enumerate_sum(bounds, expr):
    # Charge every visited prefix, including rows with empty interiors.
    budget = 1024

    def descend(point):
        nonlocal budget
        i = len(point)
        if i == len(bounds):
            return value(expr, point)
        row = bounds[i]
        stop = row[0]
        for j in range(i):
            stop += point[j] * row[j + 1]
        budget -= stop
        if budget < 0:
            raise BudgetExceeded
        return sum(descend(point + (k,)) for k in range(stop))

    return descend(())


def shape(expr, d):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 0
    if expr[0] == "var":
        assert 0 <= expr[1] < d
        return 1, 1, 1
    op, a, b = expr
    n, h, r = shape(a, d)
    m, g, s = shape(b, d)
    return n + m + 1, max(h, g) + 1, r + s if op == "*" else max(r, s)


def verify(bounds, expr, expected=None):
    d = len(bounds)
    assert 1 <= d <= 5
    for i, row in enumerate(bounds):
        assert len(row) == i + 1 and 0 <= row[0] <= 10**15
        assert all(0 <= c <= 8 for c in row[1:])
    nodes, depth, degree = shape(expr, d)
    assert nodes <= 63 and depth <= 24 and degree + d <= 10
    if expected is None:
        expected = enumerate_sum(bounds, expr)
    actual = solve(bounds, expr)
    assert type(actual) is int and actual == expected, (bounds, expr, expected, actual)


def var(i):
    return "var", i


def times(factors):
    result = 1
    for x in factors:
        result = ("*", result, x)
    return result


def falling(index, k):
    return times(("-", var(index), i) for i in range(k))


def powers():
    # The first difference has degree at most p. Equality at p+1 points
    # proves the polynomial identity. The constant term is zero by layout.
    rows = _basis()
    assert len(rows) == 10
    for p, (divisor, coeffs) in enumerate(rows):
        assert len(coeffs) == p + 1 and divisor > 0
        for t in range(p + 1):
            change = sum(c * ((t + 1)**j - t**j) for j, c in enumerate(coeffs, 1))
            assert change == divisor * t**p
        for n in range(12):
            verify(((n,),), times([var(0)] * p))
        if p <= 8:
            for row in ((0, 0), (1, 0), (5, 0), (0, 1), (1, 1), (2, 1), (3, 8)):
                verify(((4,), row), times([var(1)] * p))


def expression(rng, d, degree, levels):
    if not levels or rng.randrange(7) == 0:
        if not degree or rng.randrange(4) == 0:
            return rng.choice((-1000000, -7, -1, 0, 1, 3, 1000000))
        return var(rng.randrange(d))
    op = rng.choice(("+", "-", "*", "*"))
    if op == "*":
        left = rng.randrange(degree + 1)
        right = degree - left
    else:
        left = right = degree
    return (op, expression(rng, d, left, levels - 1),
            expression(rng, d, right, levels - 1))


def small():
    rng = Random(63489)
    checked = 0
    for trial in range(700):
        d = 1 + trial % 5
        bounds = [(0 if trial % 29 == 0 else rng.randint(1, 5),)]
        for i in range(1, d):
            row = [rng.randrange(3)] + [0] * i
            if trial % 7 == 0:
                row[0] = rng.randint(1, 3)
            elif trial % 11 == 0 and i == d - 1:
                row[0] = 0
            elif trial % 3:
                row[1 + rng.randrange(i)] = rng.choice((1, 1, 1, 2, 8))
            else:
                for j in range(i):
                    row[j + 1] = rng.randrange(3)
            bounds.append(tuple(row))
        expr = expression(rng, d, 10 - d, 4)
        if trial % 13 == 0:
            expr = ("-", expr, expr)
        elif trial % 9 == 0:
            expr = times(("+", var(rng.randrange(d)), rng.randint(-3, 3))
                         for _ in range(10 - d))
        try:
            verify(tuple(bounds), expr)
        except BudgetExceeded:
            continue
        checked += 1
    assert checked >= 500

    x, y = var(0), var(1)
    verify(((5,), (0, 1)), ("-", ("*", x, y), ("*", y, x)))
    verify(((2,), (0, 1), (0, 0, 1)), -11)
    verify(((1,), (1, 8), (1, 8, 8)), ("-", var(2), 23))
    cube = ((2,), (2, 0), (2, 0, 0), (2, 0, 0, 0))
    verify(cube + ((1, 8, 7, 6, 5),), times([var(4)] * 5))
    return checked


def huge():
    n = 10**15
    verify(((n,),), falling(0, 9), factorial(9) * comb(n, 10))
    verify(((n,), (2, 1)), falling(1, 8), factorial(8) * comb(n + 2, 10))

    # Five decreasing indices, then five more choices below the last.
    strict = ((n,),) + tuple((0,) * i + (1,) for i in range(1, 5))
    verify(strict, 1, comb(n, 5))
    verify(strict, falling(4, 5), factorial(5) * comb(n, 10))
    weak = ((n,),) + tuple((1,) + (0,) * (i - 1) + (1,) for i in range(1, 5))
    verify(weak, var(4), comb(n + 4, 6))

    # Sum the triangular volume for n by m independent outer positions.
    m, b = n - 1, n - 7
    sx, sy = comb(n, 2), comb(m, 2)
    xx = n * (n - 1) * (2 * n - 1) // 6
    yy = m * (m - 1) * (2 * m - 1) // 6
    twice = (n * m * b * (b - 1) + (2 * b - 1) * (8 * m * sx + 7 * n * sy)
             + 64 * m * xx + 49 * n * yy + 112 * sx * sy)
    verify(((n,), (m, 0), (b, 8, 7)), ("-", 0, var(2)), -(twice // 2))

    sizes = tuple(n - i for i in range(5))
    fixed = tuple((size,) + (0,) * i for i, size in enumerate(sizes))
    polynomial = times(("-", i - 2, var(i)) for i in range(5))
    expected = prod((i - 2) * size - comb(size, 2) for i, size in enumerate(sizes))
    verify(fixed, polynomial, expected)

    # Weight each outer point by the product of its four one-based indices.
    # The inner sum is triangular in b + 8 times their zero-based sum.
    w = comb(n + 1, 2)
    first = 2 * comb(n + 1, 3)
    second = 6 * comb(n + 1, 4) + first
    linear = 4 * first * w**3
    quadratic = 4 * second * w**3 + 12 * first**2 * w**2
    expected = (b * (b + 1) * w**4 + 8 * (2 * b + 1) * linear + 64 * quadratic) // 2
    outer = tuple((n,) + (0,) * i for i in range(4))
    verify(outer + ((b, 8, 8, 8, 8),), times(("+", var(i), 1) for i in range(5)), expected)

    # Opposite positions of the last range cancel for every outer prefix.
    stop = 17
    for i in range(4):
        stop = ("+", stop, ("*", 8, var(i)))
    centered = ("-", ("+", ("*", 2, var(4)), 1), stop)
    repeated = times([var(0), var(1), var(1), var(3), centered])
    wide = ((n,), (n, 8), (n, 8, 8), (n, 8, 8, 8), (17, 8, 8, 8, 8))
    verify(wide, repeated, 0)
    verify(((n,), (0, 0), (n, 8, 8)), -3, 0)


if __name__ == "__main__":
    powers()
    small()
    huge()
