"""Bounded exhaustive tests and analytical checks for nested range sums."""

from math import comb, factorial, prod
from itertools import product
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def evaluate(expr, positions):
    if type(expr) is int:
        return expr
    op = expr[0]
    if op == "var":
        return positions[expr[1]]
    a = evaluate(expr[1], positions)
    b = evaluate(expr[2], positions)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    assert op == "*"
    return a * b


def exhaustive(bounds, expr):
    budget = 1600

    def walk(positions):
        nonlocal budget
        if len(positions) == len(bounds):
            return evaluate(expr, positions)
        row = bounds[len(positions)]
        stop = row[0]
        for j in range(len(positions)):
            stop += positions[j] * row[j + 1]
        budget -= stop
        assert budget >= 0, bounds
        total = 0
        for x in range(stop):
            total += walk(positions + (x,))
        return total

    return walk(())


def stats(expr, d):
    if type(expr) is int:
        assert abs(expr) <= 1000000
        return 1, 1, 0
    if expr[0] == "var":
        assert 0 <= expr[1] < d
        return 1, 1, 1
    op, left, right = expr
    assert op in ("+", "-", "*")
    ln, lh, ld = stats(left, d)
    rn, rh, rd = stats(right, d)
    return 1 + ln + rn, 1 + max(lh, rh), ld + rd if op == "*" else max(ld, rd)


def check(bounds, expr, expected=None):
    d = len(bounds)
    assert 1 <= d <= 5
    for i, row in enumerate(bounds):
        assert len(row) == i + 1 and 0 <= row[0] <= 10**15
        assert all(0 <= k <= 8 for k in row[1:])
    nodes, depth, degree = stats(expr, d)
    assert nodes <= 63 and depth <= 24 and degree + d <= 10
    if expected is None:
        expected = exhaustive(bounds, expr)
    result = solve(bounds, expr)
    assert type(result) is int and result == expected, (bounds, expr, expected, result)


def variable(index):
    return ("var", index)


def falling(index, k):
    expression = variable(index)
    for j in range(1, k):
        expression = ("*", expression, ("-", variable(index), j))
    return expression if k else 1


def random_checks():
    rng = Random(48531)

    def expression(degree, depth):
        if not depth or rng.randrange(5) == 0:
            if degree and rng.randrange(4):
                return variable(rng.randrange(d))
            return rng.choice((-1000000, -7, -1, 0, 2, 15, 1000000))
        op = rng.choice(("+", "-", "*", "*"))
        if op == "*":
            part = rng.randrange(degree + 1)
            a = expression(part, depth - 1)
            b = expression(degree - part, depth - 1)
        else:
            a = expression(degree, depth - 1)
            b = a if rng.randrange(8) == 0 else expression(degree, depth - 1)
        return (op, a, b)

    for trial in range(560):
        d = 1 + trial % 5
        bounds = []
        largest = []
        volume = 1
        for i in range(d):
            coeffs = [rng.choice((0, 0, 1, 1, 2, 3, 8)) for _ in range(i)]
            constant = rng.randrange(1, 5) if trial % 3 else rng.randrange(4)
            stop = constant + sum(c * p for c, p in zip(coeffs, largest))
            # Bound all visits at each level, including prefixes that die out.
            if volume * stop > 300:
                constant = min(2, 300 // volume)
                coeffs = [0] * i
                stop = constant
            bounds.append((constant, *coeffs))
            largest.append(max(0, stop - 1))
            volume *= max(1, stop)
        check(tuple(bounds), expression(10 - d, rng.randrange(1, 6)))


def boundaries():
    for d in range(1, 6):
        others = tuple((2,) + (0,) * i for i in range(d - 1))
        for k in range(11 - d):
            power = 1
            for _ in range(k):
                power = ("*", power, variable(d - 1))
            for c in (0, 1, 2, 7):
                for slope in (0, 1, 8):
                    bound = (c,) + (slope,) * (d - 1)
                    check(others + (bound,), power)

    for k in range(10):
        for stop in range(12):
            check(((stop,),), falling(0, k))
    for k in range(9):
        for constant in (0, 1, 2, 11):
            check(((12,), (constant, 7)), falling(1, k))

    x, y, z = map(variable, range(3))
    square = ("*", ("-", x, z), ("-", x, z))
    check(((4,), (0, 1), (1, 2, 1)), ("-", square, ("*", y, ("+", z, -3))))
    check(((3,), (2, 3), (1, 0, 1)), ("-", square, square))
    check(((0,),), -12)
    check(((1,), (0, 1), (5, 2, 1)), 7)
    check(((5,), (2, 0), (0, 0, 0)), z)
    check(((3,), (7, 0), (4, 0, 0)), ("*", ("-", y, y), square))
    check(((4,), (1, 2), (2, 1, 2)), 0)
    # Unequal fixed lengths and asymmetric powers expose any axis swap.
    asym = ("-", ("*", square, ("*", y, y)), ("*", x, ("*", z, ("*", z, z))))
    for axis, last in (((3, 0), (2, 0, 5)), ((3, 0), (2, 5, 0)),
                       ((2, 5), (3, 0, 0)), ((3, 0), (7, 0, 0)),
                       ((3, 1), (0, 1, 0)), ((1, 1), (1, 0, 1))):
        check(((4,), axis, last), asym)


def analytical():
    n = 10**15
    # Repeated inclusive prefix sums of a falling factorial.
    for d in range(1, 6):
        k = 10 - d
        bounds = ((n,),) + tuple((1,) + (0,) * (i - 1) + (1,) for i in range(1, d))
        check(bounds, falling(d - 1, k), factorial(k) * comb(n + d - 1, k + d))

    # Summing odd numbers in each independent dimension gives a square.
    lengths = (n, n - 11, n - 37, 5, 91)
    bounds = tuple((stop,) + (0,) * i for i, stop in enumerate(lengths))
    expr = 1
    for i in range(5):
        expr = ("*", expr, ("+", ("*", 2, variable(i)), 1))
    check(bounds, expr, prod(lengths) ** 2)

    # A tiny outer rectangle and an enormous affine inner range.
    check(((3,), (4, 0), (n, 8, 7)), falling(2, 7),
          factorial(7) * sum(comb(n + 8*i + 7*j, 8) for i in range(3) for j in range(4)))
    check(((6,), (n, 5)), falling(1, 8),
          factorial(8) * sum(comb(n + 5*i, 9) for i in range(6)))
    four = ((2,), (2, 0), (2, 0, 0), (2, 0, 0, 0))
    lengths = (n + 8*a + 6*b + 3*c + d for a, b, c, d in product(range(2), repeat=4))
    check(four + ((n, 8, 6, 3, 1),), falling(4, 5),
          factorial(5) * sum(comb(length, 6) for length in lengths))

    # Place the independent axis in each of the three positions.
    m = n - 11
    expected = comb(m, 2) * factorial(6) * comb(n + 1, 8)
    check(((m,), (n, 0), (1, 0, 1)), ("*", variable(0), falling(2, 6)), expected)
    check(((n,), (m, 0), (1, 1, 0)), ("*", variable(1), falling(2, 6)), expected)
    check(((n,), (1, 1), (m, 0, 0)), ("*", variable(2), falling(1, 6)), expected)

    # Strict nesting selects each five-element subset once.
    staircase = ((n,), (0, 1), (0, 0, 1), (0, 0, 0, 1), (0, 0, 0, 0, 1))
    check(staircase, -71, -71 * comb(n, 5))
    check(((1,), (0, 8), (n, 8, 8)), variable(2), 0)
    check(((n,), (n, 8), (0, 0, 0)), -3, 0)


if __name__ == "__main__":
    boundaries()
    random_checks()
    analytical()
