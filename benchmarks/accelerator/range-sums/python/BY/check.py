"""Exhaustive small ranges and independent identities at large stops."""

import random
import sys
from math import comb, factorial
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import _power, solve


def evaluate(expr, point):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return point[expr[1]]
    a = evaluate(expr[1], point)
    b = evaluate(expr[2], point)
    if expr[0] == "+":
        return a + b
    if expr[0] == "-":
        return a - b
    assert expr[0] == "*"
    return a * b


def brute(bounds, expr):
    budget = 2048

    def visit(point):
        nonlocal budget
        if len(point) == len(bounds):
            return evaluate(expr, point)
        row = bounds[len(point)]
        stop = row[0]
        for j, value in enumerate(point):
            stop += value * row[j + 1]
        budget -= stop
        assert budget >= 0
        return sum(visit(point + (v,)) for v in range(stop))

    return visit(())


def check(bounds, expr, expected=None):
    if expected is None:
        expected = brute(bounds, expr)
    result = solve(bounds, expr)
    assert type(result) is int and result == expected, (bounds, expr, expected, result)


def power(var, degree, falling=False):
    expr = 1
    for j in range(degree):
        factor = ("-", var, j) if falling else var
        expr = ("*", expr, factor)
    return expr


def small_enough(bounds):
    # The coefficients are nonnegative, so taking the last position at
    # every level bounds all other prefixes, including the work above leaves.
    maximum = []
    prefixes = 1
    visits = 0
    for row in bounds:
        size = row[0] + sum(x * k for x, k in zip(maximum, row[1:]))
        if size == 0:
            break
        maximum.append(size - 1)
        prefixes *= size
        visits += prefixes
    return visits <= 2048


def formula(rng, d, degree, depth):
    if not degree or not depth or rng.randrange(5) == 0:
        if degree and rng.randrange(3):
            return ("var", rng.randrange(d))
        return rng.choice((-1_000_000, -3, -1, 0, 1, 5, 1_000_000))
    op = rng.choice(("+", "-", "*", "*"))
    a = b = degree
    if op == "*":
        a = rng.randrange(degree + 1)
        b = degree - a
    return (op, formula(rng, d, a, depth - 1), formula(rng, d, b, depth - 1))


def random_checks():
    rng = random.Random(3652)
    for trial in range(640):
        d = rng.randrange(1, 6)
        while True:
            rows = [(rng.randrange(1, 6),)]
            for i in range(1, d):
                mode = trial % 4
                if mode == 0:
                    slopes = (0,) * i
                elif mode == 1:
                    parent = rng.randrange(i)
                    slopes = tuple(int(j == parent) for j in range(i))
                else:
                    choices = (0, 0, 0, 1, 2, 3, 8) if mode == 2 else (0, 1, 1, 2)
                    slopes = tuple(rng.choice(choices) for _ in range(i))
                rows.append((rng.randrange(4),) + slopes)
            bounds = tuple(rows)
            if small_enough(bounds):
                break

        x = ("var", rng.randrange(d))
        y = ("var", d - 1)
        if trial % 11 == 0:
            expr = ("-", ("*", x, y), ("*", y, x))
        elif trial % 11 == 1:
            expr = ("+", ("*", y, y), ("-", x, 7))
        elif trial % 11 == 2:
            expr = power(y, 10 - d)
        elif trial % 11 == 3:
            expr = rng.choice((-99, 0, 123))
        else:
            expr = formula(rng, d, 10 - d, 5)
        check(bounds, expr)


def targeted_checks():
    x, y, z = ("var", 0), ("var", 1), ("var", 2)
    for degree in range(10):
        # Coefficient-wise check of P(t+1)-P(t) = divisor * t**degree.
        divisor, coeffs = _power(degree)
        assert coeffs[0] == 0 and len(coeffs) == degree + 2
        for i in range(degree + 1):
            got = sum(coeffs[j] * comb(j, i) for j in range(i + 1, len(coeffs)))
            assert got == (divisor if i == degree else 0)
        for n in range(12):
            check(((n,),), power(x, degree))

    # All six terms of the two-variable quadratic path in one expression.
    quadratic = ("+", ("*", ("+", x, 2), ("-", x, y)),
                 ("*", ("-", y, 3), ("+", y, 4)))
    for n in (1, 2, 7):
        for c in (0, 1, 2, 7):
            for m in range(9):
                check(((n,), (c, m)), quadratic)

    for degree in range(9):
        expr = ("-", power(y, degree), power(x, degree))
        for c in (0, 1, 2, 13):
            for slope in (1, 2, 8):
                check(((5,), (c, slope)), expr)
    for degree in range(8):
        check(((3,), (1, 2), (2, 3, 8)), power(z, degree))
    check(((0,), (2, 0), (0, 1, 1)), z)
    check(((1,), (0, 1), (10, 3, 1)), -17)
    check(((4,), (1, 0), (0, 0, 8)), ("-", x, y))
    check(((4,), (1, 1), (2, 0, 1)), ("-", y, ("+", y, 1)))
    # Dense expansion with five indices and several dependent bounds.
    linear = ("+", ("-", x, y), ("+", z, ("-", ("var", 3), ("var", 4))))
    check(((2,), (1, 1), (1, 1, 1), (1, 1, 1, 1), (2, 1, 1, 1, 1)),
          power(linear, 5))


def large_checks():
    n = 10**15
    x, y, z = ("var", 0), ("var", 1), ("var", 2)
    first = n * (n - 1) // 2
    second = n * (n - 1) * (2 * n - 1) // 6

    # A falling factorial of degree k counts ordered selections of k
    # distinct objects. Each strict outer bound adds a larger index.
    check(((n,),), power(x, 9, True), factorial(9) * comb(n, 10))
    check(((n,), (1, 1)), power(y, 8, True), factorial(8) * comb(n + 1, 10))
    strict = ((n,), (0, 1), (0, 0, 1), (0, 0, 0, 1), (0, 0, 0, 0, 1))
    check(strict, power(("var", 4), 5, True), factorial(5) * comb(n, 10))

    # The first m positive odd numbers sum to m squared.
    check(((n,), (n, 8)), ("+", ("*", 2, y), 1),
          n**3 + 16 * n * first + 64 * second)
    check(((n,), (n, 0), (n, 2, 3)), ("+", ("*", 2, z), 1),
          n**4 + 10 * n**2 * first + 13 * n * second + 12 * first**2)

    box = tuple((n,) + (0,) * i for i in range(5))
    gap = ("-", x, y)
    check(box, ("*", ("*", gap, gap), z), n**2 * (n**2 - 1) // 6 * first * n**2)
    check(((n,), (0, 0), (n, 1, 1)), ("-", z, 4), 0)

    # Summing odd numbers gives the square of the fifth stop. Across
    # the box its mean is 11n-10 and its variance is 10(n**2-1).
    four_axes = box[:4] + ((n, 2, 4, 6, 8),)
    check(four_axes, ("+", 1, ("*", 2, ("var", 4))),
          n**4 * ((11 * n - 10)**2 + 10 * (n**2 - 1)))


if __name__ == "__main__":
    random_checks()
    targeted_checks()
    large_checks()
    print("Passed 640 random cases, power and boundary checks and eight large identities.")
