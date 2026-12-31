"""Literal loops, exact coefficient checks and large combinatorial identities."""

from math import comb, factorial
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import _rule, solve


def value(expr, prefix):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return prefix[expr[1]]
    x = value(expr[1], prefix)
    y = value(expr[2], prefix)
    if expr[0] == "+":
        return x + y
    if expr[0] == "-":
        return x - y
    return x * y


def exhaustive(bounds, expr):
    """Cap all visited prefixes, including those ending before the last loop."""
    remaining = 2048

    def visit(prefix):
        nonlocal remaining
        if len(prefix) == len(bounds):
            return value(expr, prefix)
        row = bounds[len(prefix)]
        stop = row[0]
        for j, x in enumerate(prefix):
            stop += row[j + 1] * x
        if stop > remaining:
            raise AssertionError("oracle limit exceeded")
        remaining -= stop
        return sum(visit(prefix + (j,)) for j in range(stop))

    return visit(())


def check(bounds, expr, expected=None):
    if expected is None:
        expected = exhaustive(bounds, expr)
    answer = solve(bounds, expr)
    assert type(answer) is int and answer == expected, (bounds, expr, expected, answer)


def verify_rules():
    # The coefficient of x**j in (x+1)**i - x**i is C(i,j) when j < i.
    for k in range(10):
        den, cs = _rule(k)
        assert den > 0 and len(cs) == k + 1
        for j in range(k + 1):
            diff = sum(c * comb(i, j) for i, c in enumerate(cs, 1) if i > j)
            assert diff == (den if j == k else 0), (k, j)


def falling(index, degree):
    x = ("var", index)
    expr = 1
    for i in range(degree):
        expr = ("*", expr, ("-", x, i))
    return expr


def small():
    # Constant limits and both strict and inclusive outer-dependent limits.
    for k in range(10):
        for n in (0, 1, 2, 4, 11):
            check(((n,),), falling(0, k))
        if k < 9:
            for base, slope in ((0, 1), (1, 1), (2, 1), (3, 1), (1, 8)):
                check(((6,), (base, slope)), falling(1, k))

    x, y, z = ("var", 0), ("var", 1), ("var", 2)
    # y is always zero when live. It still removes the x=0 branch.
    check(((2,), (0, 1), (4, 0, 8)), ("+", x, y))
    check(((2,), (0, 1), (4, 0, 8)), ("*", y, z))
    check(((3,), (1, 0), (0, 0, 8)), 37)
    check(((3,), (4, 0), (5, 0, 0)), ("-", ("*", x, z), ("*", z, x)))
    check(((4,), (3, 1), (0, 3, 1)), ("*", ("-", y, z), ("+", x, y)))

    # All five variables occur in every factor. Some prefixes have no children.
    dense = ((2,), (1, 1), (0, 1, 1), (0, 1, 1, 1), (1, 1, 1, 1, 1))
    factor = ("-", ("+", x, y), ("+", z, ("-", ("var", 3), ("var", 4))))
    expr = factor
    for _ in range(4):
        expr = ("*", expr, factor)
    check(dense, expr)
    check(dense, -11)

    # Exercise 63 nodes with cancellation and a separate depth-24 expression.
    pairs = [("-", ("var", i % 3), i - 5) for i in range(16)]
    while len(pairs) > 1:
        pairs = [("-", a, b) for a, b in zip(pairs[::2], pairs[1::2])]
    check(((7,), (1, 1), (0, 1, 2)), pairs[0])
    deep = x
    for _ in range(23):
        deep = ("-", -1000000, deep)
    check(((5,),), deep)


def random_cases():
    rng = Random(915374)
    for trial in range(640):
        depth = rng.randint(1, 5)
        limit = 10 - depth
        bounds = []
        maxima = []
        budget = 240
        for i in range(depth):
            base = rng.randint(0 if i else 1, 4)
            slopes = [rng.choice((0, 0, 1, 1, 2, 3, 8)) for _ in range(i)]
            if trial % 6 == 0:
                slopes = [0] * i
            top = base + sum(x * y for x, y in zip(slopes, maxima))
            if top > budget:
                top = base = rng.randint(1, min(budget, 4))
                slopes = [0] * i
            bounds.append((base, *slopes))
            maxima.append(max(0, top - 1))
            budget //= max(1, top)

        def expression(height, degree):
            if not height or rng.randrange(6) == 0:
                if degree and rng.randrange(4):
                    return ("var", rng.randrange(depth))
                return rng.randint(-11, 11)
            op = rng.choice(("+", "-", "*", "*"))
            if op == "*":
                split = rng.randint(0, degree)
                return (op, expression(height - 1, split), expression(height - 1, degree - split))
            return (op, expression(height - 1, degree), expression(height - 1, degree))

        if trial % 5 == 0:
            expr = 1
            for _ in range(limit):
                index = rng.randrange(depth)
                expr = ("*", expr, ("+", ("var", index), rng.randint(-3, 3)))
        else:
            expr = expression(4, limit)
        check(tuple(bounds), expr)


def large():
    n = 10**15
    x, y, z = ("var", 0), ("var", 1), ("var", 2)
    # Summing (x+1)**10 - x**10 telescopes. Horner form has degree nine.
    telescope = 10
    for k in range(8, -1, -1):
        telescope = ("+", ("*", x, telescope), comb(10, k))
    check(((n,),), telescope, n**10)

    # Strict descending choices followed by five ordered distinct objects below them.
    strict = ((n,), (0, 1), (0, 0, 1), (0, 0, 0, 1), (0, 0, 0, 0, 1))
    check(strict, 1, comb(n, 5))
    check(strict, falling(4, 5), factorial(5) * comb(n, 10))
    check(((n,), (2, 1)), falling(1, 8), factorial(8) * comb(n + 2, 10))
    weak = ((n,), (1, 1), (1, 0, 1), (1, 0, 0, 1), (1, 0, 0, 0, 1))
    check(weak, 1, comb(n + 4, 5))

    # The inner odd numbers sum to the square of the affine limit.
    m, c = n - 7, n - 13
    sx, sy = n * (n - 1) // 2, m * (m - 1) // 2
    sxx, syy = sx * (2 * n - 1) // 3, sy * (2 * m - 1) // 3
    answer = (n * m * c**2 + 64 * m * sxx + 9 * n * syy
              + 16 * m * c * sx + 6 * n * c * sy + 48 * sx * sy)
    check(((n,), (m, 0), (c, 8, 3)), ("+", ("*", 2, z), 1), answer)

    # Equal independent dimensions share powers. Unused dimensions still multiply.
    grid = ((n,), (n, 0), (m, 0, 0), (17, 0, 0, 0), (n, 0, 0, 0, 0))
    square = ("*", ("-", x, y), ("-", x, y))
    check(grid, ("*", -3, square), -3 * n**2 * (n**2 - 1) // 6 * m * 17 * n)
    check(((n,), (1, 0), (0, 0, 8)), -1000000, 0)


if __name__ == "__main__":
    verify_rules()
    small()
    random_cases()
    large()
    print("Passed power identities, focused checks, 640 random cases and eight large cases.")
