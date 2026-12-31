"""A capped independent range interpreter and large algebraic checks."""

import sys
from math import comb, factorial
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


class TooManyPrefixes(Exception):
    pass


def interpret(expr, point):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return point[expr[1]]
    op, a, b = expr
    x = interpret(a, point)
    y = interpret(b, point)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def exhaustive(bounds, expr):
    remaining = 384
    point = [0] * len(bounds)

    def loop(level):
        nonlocal remaining
        if level == len(bounds):
            return interpret(expr, point)
        row = bounds[level]
        stop = row[0]
        for j in range(level):
            stop += row[j+1] * point[j]
        if stop > remaining:
            raise TooManyPrefixes
        remaining -= stop
        subtotal = 0
        for t in range(stop):
            point[level] = t
            subtotal += loop(level + 1)
        return subtotal

    return loop(0)


def shape(expr, depth):
    if type(expr) is int:
        assert abs(expr) <= 10**6
        return 1, 1, 0
    if expr[0] == "var":
        assert 0 <= expr[1] < depth
        return 1, 1, 1
    op, x, y = expr
    assert op in ("+", "-", "*")
    m, h, a = shape(x, depth)
    n, k, b = shape(y, depth)
    return 1 + m + n, 1 + max(h, k), a + b if op == "*" else max(a, b)


def verify(bounds, expr, expected=None):
    assert 1 <= len(bounds) <= 5
    for i, row in enumerate(bounds):
        assert len(row) == i + 1 and 0 <= row[0] <= 10**15
        assert all(0 <= c <= 8 for c in row[1:])
    nodes, height, degree = shape(expr, len(bounds))
    assert nodes <= 63 and height <= 24 and degree + len(bounds) <= 10
    if expected is None:
        expected = exhaustive(bounds, expr)
    result = solve(bounds, expr)
    assert type(result) is int and result == expected, (bounds, expr, result, expected)
    return result


def random_case(seed):
    rng = Random(seed)
    d = rng.randrange(1, 6)
    mode = rng.randrange(6)
    rows = [(rng.randint(1, 4),)]
    for i in range(1, d):
        slopes = [0] * i
        constant = rng.randint(1, 3)
        if mode == 1:
            slopes[i-1] = 1
            constant = rng.randint(0, 1)
        elif mode == 2:
            slopes[rng.randrange(i)] = 1
            constant = rng.randint(0, 2)
        elif mode == 3:
            slopes = [rng.randrange(3) for _ in range(i)]
            constant = rng.randrange(3)
        elif mode == 4 and i == d - 1:
            slopes[rng.randrange(i)] = rng.randint(2, 8)
            constant = rng.randint(0, 2)
        elif mode == 5:
            slopes[0] = rng.randint(0, 1)
            constant = rng.randint(0, 1)
        rows.append((constant, *slopes))
    if seed % 23 == 0:
        i = rng.randrange(d)
        rows[i] = (0,) * (i + 1)

    def expression(height, budget):
        if not budget or height == 1 or rng.randrange(6) == 0:
            if not budget or rng.randrange(5) == 0:
                return rng.choice((-10**6, -7, -1, 0, 1, 3, 10**6))
            return "var", rng.randrange(d)
        op = rng.choice(("+", "-", "*", "*"))
        if op == "*":
            a = rng.randrange(budget + 1)
            b = budget - a
        else:
            a = b = budget
        left = expression(height - 1, a)
        if a <= b and rng.randrange(5) == 0:
            right = left
        else:
            right = expression(height - 1, b)
        return op, left, right

    return tuple(rows), expression(rng.randint(3, 6), 10 - d)


def falling(variable, order):
    expr = variable
    for k in range(1, order):
        expr = ("*", expr, ("-", variable, k))
    return expr


def small_cases():
    checked = 0
    signs = set()
    for seed in range(800):
        bounds, expr = random_case(seed)
        try:
            result = verify(bounds, expr)
        except TooManyPrefixes:
            continue
        checked += 1
        signs.add((result > 0) - (result < 0))
    assert checked >= 600 and signs == {-1, 0, 1}

    x, y, z = (("var", i) for i in range(3))
    square = ("*", ("-", y, x), ("-", y, x))
    for n in range(6):
        for a in range(4):
            bounds = ((n,), (a, 2), (0, 1, 1))
            verify(bounds, ("*", square, ("-", z, 3)))
            verify(bounds, ("-", ("*", x, y), ("*", y, x)))
    for degree in range(1, 9):
        verify(((3,), (0, 1)), falling(y, degree))
        verify(((4,), (2, 8)), falling(y, degree))
    # With x in {0,1}, y ranges up to 1+x. Its eighth power equals y,
    # including when another term subtracts the entire linear part.
    eighth = y
    for _ in range(7):
        eighth = ("*", eighth, y)
    binary = ((2,), (1, 1))
    verify(binary, eighth)
    verify(binary, ("-", eighth, y))
    verify(binary, ("+", 7, ("-", eighth, y)))
    for degree in range(1, 10):
        verify(((11,),), falling(x, degree))
    verify(((11,),), -10**6)
    # Zero maximum index can mean an absent row or a single row at zero.
    verify(((2,), (0, 1), (2, 1, 8)), ("+", ("-", x, y), z))
    verify(((1,), (0, 8)), 55)
    verify(((1,), (1, 2), (1, 8, 0)), ("-", -2, z))
    nested = x
    for _ in range(23):
        nested = ("-", 3, nested)
    verify(((5,),), nested)
    return checked


def huge_cases():
    n = 10**15
    x, y, z, w, t = (("var", i) for i in range(5))
    # Strict chains correspond to choosing a subset in decreasing order.
    strict = ((n,), (0, 1), (0, 0, 1), (0, 0, 0, 1), (0, 0, 0, 0, 1))
    verify(strict, -13, -13 * comb(n, 5))
    verify(strict, falling(t, 5), factorial(5) * comb(n, 10))
    verify(((n,),), falling(x, 9), factorial(9) * comb(n, 10))

    # Sum of squared pairwise distances on a uniform integer interval.
    gap = ("-", x, y)
    m = n - 2
    verify(((n,), (n, 0), (m, 0, 0)),
           ("*", ("*", gap, gap), ("-", ("*", 2, z), 5)),
           n*n*(n*n - 1)//6 * m*(m - 6))

    # The first L odd numbers sum to L squared. Compute the second moment
    # of L by adding independent variances and the squared mean.
    weights = (8, 5, 2, 7)
    box = ((n,), (n, 0), (n, 0, 0), (n, 0, 0, 0))
    mean_twice = 2*n + (n-1)*sum(weights)
    variance_times_twelve = (n*n - 1)*sum(v*v for v in weights)
    verify(box + ((n, *weights),), ("+", ("*", 2, t), 1),
           n**4 * (3*mean_twice**2 + variance_times_twelve) // 12)

    # Pair t with L-1-t. The odd factor changes sign while the other
    # factors stay fixed. Only the added one per point survives.
    length = ("+", ("+", ("*", 8, x), ("*", 3, y)), ("+", ("*", 2, z), w))
    odd = ("-", ("+", ("*", 2, t), 1), length)
    even = ("*", ("+", t, 1), ("-", length, t))
    expr = ("+", ("*", odd, ("*", even, even)), ("-", 2, 1))
    assert shape(expr, 5)[0] == 63
    verify(box + ((0, 8, 3, 2, 1),), expr, 7*n**4*(n-1))
    verify(((n,), (0, 0), (n, 8, 8)), ("-", z, x), 0)


if __name__ == "__main__":
    count = small_cases()
    huge_cases()
    print(f"Passed {count} random exhaustive checks, fixed cases and seven analytical sums.")
