"""Tiny direct enumeration and independent counting identities."""

from math import comb, factorial
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def shape(expr, d, depth=1):
    assert depth <= 24
    if type(expr) is int:
        assert abs(expr) <= 1000000
        return 0, 1
    assert type(expr) is tuple
    if expr[0] == "var":
        assert len(expr) == 2 and 0 <= expr[1] < d
        return 1, 1
    op, left, right = expr
    assert op in ("+", "-", "*")
    x, nx = shape(left, d, depth + 1)
    y, ny = shape(right, d, depth + 1)
    return x + y if op == "*" else max(x, y), 1 + nx + ny


def evaluate(expr, point):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return point[expr[1]]
    op, left, right = expr
    a, b = evaluate(left, point), evaluate(right, point)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    return a * b


def oracle(bounds, expr):
    visits = 0

    def visit(prefix):
        nonlocal visits
        if len(prefix) == len(bounds):
            return evaluate(expr, prefix)
        row = bounds[len(prefix)]
        stop = row[0] + sum(row[j + 1] * x for j, x in enumerate(prefix))
        visits += stop
        assert visits <= 2048
        total = 0
        for i in range(stop):
            total += visit(prefix + (i,))
        return total

    return visit(())


def check(bounds, expr, expected=None):
    assert 1 <= len(bounds) <= 5
    for i, row in enumerate(bounds):
        assert len(row) == i + 1 and 0 <= row[0] <= 10**15
        assert all(0 <= v <= 8 for v in row[1:])
    degree, nodes = shape(expr, len(bounds))
    assert degree + len(bounds) <= 10 and nodes <= 63
    if expected is None:
        expected = oracle(bounds, expr)
    got = solve(bounds, expr)
    assert type(got) is int and got == expected, (bounds, expr, expected, got)


def power(x, n):
    if n == 0:
        return 1
    result = x
    for _ in range(n - 1):
        result = ("*", result, x)
    return result


def falling(x, n):
    result = x
    for j in range(1, n):
        result = ("*", result, ("-", x, j))
    return result


def randomized():
    rng = Random(93564)

    def expression(d, degree, depth):
        if not depth or rng.randrange(5) == 0:
            if not degree or rng.randrange(4) == 0:
                return rng.choice((-1000000, -8, -1, 0, 1, 3, 1000000))
            return "var", rng.randrange(d)
        op = rng.choice(("+", "-", "*", "*"))
        if op == "*":
            left = rng.randrange(degree + 1)
            right = degree - left
        else:
            left = right = degree
        a = expression(d, left, depth - 1)
        b = a if left == right and rng.randrange(6) == 0 else expression(d, right, depth - 1)
        return op, a, b

    for trial in range(720):
        d = rng.randint(1, 5)
        bounds = []
        # Keep even the full rectangle containing these loops small.
        maxima = []
        width = 1
        visits = 0
        for i in range(d):
            base = rng.randrange(0 if trial % 4 == 0 else 1, 5)
            if trial % 7 == 0:
                slopes = (0,) * i
            else:
                slopes = tuple(rng.choice((0, 0, 0, 1, 1, 2, 3, 8)) for _ in range(i))
            stop = base + sum(a * x for a, x in zip(slopes, maxima))
            if visits + width * stop * (d - i) > 640:
                base, slopes, stop = 1, (0,) * i, 1
            bounds.append((base,) + slopes)
            maxima.append(max(0, stop - 1))
            width *= stop
            visits += width
        expr = expression(d, 10 - d, 3 if trial % 11 == 0 else 4)
        x = ("var", rng.randrange(d))
        if trial % 11 == 0:
            expr = ("-", ("+", expr, x), expr)
        elif trial % 11 == 1:
            expr = power(x, 10 - d)
        elif trial % 11 == 2:
            expr = ("-", ("*", x, x), ("*", x, x))
        elif trial % 11 == 3:
            expr = rng.choice((-17, 0, 3))
        check(tuple(bounds), expr)


def boundaries():
    # More than k + 1 distinct stops for every degree-k power sum.
    for k in range(10):
        for n in range(14):
            check(((n,),), power(("var", 0), k))
    for base in (0, 1, 2, 7):
        for rate in (1, 3, 8):
            for k in range(9):
                check(((4,), (base, rate)), power(("var", 1), k))
        for k in range(8):
            check(((3,), (2, 1), (base, 2, 3)), power(("var", 2), k))

    # An inner index can only be zero, but some prefixes have no index.
    for bounds in (((2,), (0, 1)), ((2,), (0, 1), (2, 0, 8)),
                   ((2,), (0, 1), (0, 0, 1)), ((2,), (1, 0), (0, 1, 8))):
        check(bounds, ("+", 19, ("var", 1)))
    check(((1,), (1, 7), (1, 3, 5)), ("-", -5, ("var", 2)))
    check(((3,), (0, 1), (1, 2, 3)), ("-", ("*", ("var", 1), ("var", 0)),
                                       ("*", ("var", 0), ("var", 1))))


    # Maximum size, maximum depth, and a high-coefficient product.
    terms = [("var", j % 5) if j % 4 else 1000000 for j in range(32)]
    while len(terms) > 1:
        terms = [("-", terms[j], terms[j + 1]) for j in range(0, len(terms), 2)]
    nested = ((3,), (1, 1), (0, 1, 1), (2, 0, 0, 1), (1, 0, 0, 1, 1))
    check(nested, terms[0])
    chain = ("var", 4)
    for _ in range(23):
        chain = ("-", -1000000, chain)
    check(nested, chain)
    coefficient = ("*", power(-1000000, 13), power(-1000000, 14))
    check(nested, ("*", coefficient, power(("var", 4), 5)))
    check(((1,), (1, 2), (1, 7, 8), (1, 8, 2, 8), (1, 4, 4, 4, 4)), chain)
    check(((1,), (3, 7), (0, 8, 2)), ("-", ("var", 2), ("var", 1)))


def huge():
    n = 10**15
    x, y, z, u, v = (("var", i) for i in range(5))
    # Falling products count ordered selections below the current position.
    check(((n,),), falling(x, 9), factorial(9) * comb(n, 10))
    chain = ((n,), (0, 1), (0, 0, 1), (0, 0, 0, 1), (0, 0, 0, 0, 1))
    check(chain, falling(v, 5), factorial(5) * comb(n, 10))
    check(chain, ("-", v, 17), comb(n, 6) - 17 * comb(n, 5))

    # Sum binomial coefficients along four independent axes by taking
    # consecutive differences of their antiderivatives in the integer grid.
    outer = ((n,), (n, 0), (n, 0, 0), (n, 0, 0, 0))
    surface = outer + ((n, 1, 1, 1, 1),)
    count = sum((-1)**(4 - j) * comb(4, j) * comb((j + 1) * n, 10) for j in range(5))
    check(surface, falling(v, 5), factorial(5) * count)

    s1 = n * (n - 1) // 2
    s2 = n * (n - 1) * (2 * n - 1) // 6
    cube = outer + ((n, 0, 0, 0, 0),)
    check(cube, ("*", power(("-", x, y), 2), ("*", z, ("*", u, v))),
          (2 * n * s2 - 2 * s1**2) * s1**3)
    check(((n,), (n, 8)), y, n * s1 + (8 * n - 4) * s1 + 32 * s2)
    check(((n,), (n, 0), (0, 0, 0)), -1000000, 0)


if __name__ == "__main__":
    randomized()
    boundaries()
    huge()
    print("720 random cases, power and shape boundaries, and seven huge identities passed.")
