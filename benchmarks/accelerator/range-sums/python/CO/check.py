"""Compare exact nested sums with capped enumeration and counting identities."""

from math import comb, factorial
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


class TooManyPoints(Exception):
    pass


def literal(bounds, expr):
    """Visit actual positions only, counting partial prefixes against the cap."""
    remaining = 320
    point = []

    def value(node):
        if type(node) is int:
            return node
        if node[0] == "var":
            return point[node[1]]
        op, left, right = node
        a, b = value(left), value(right)
        if op == "+":
            return a + b
        if op == "-":
            return a - b
        assert op == "*"
        return a * b

    def visit():
        nonlocal remaining
        if len(point) == len(bounds):
            return value(expr)
        stop, *coefficients = bounds[len(point)]
        for j, weight in enumerate(coefficients):
            stop += weight * point[j]
        remaining -= stop
        if remaining < 0:
            raise TooManyPoints
        total = 0
        for index in range(stop):
            point.append(index)
            total += visit()
            point.pop()
        return total

    return visit()


def verify(bounds, expr, expected):
    actual = solve(bounds, expr)
    assert type(actual) is int and actual == expected, (bounds, expr, actual, expected)


def var(i):
    return ("var", i)


def product(terms):
    it = iter(terms)
    answer = next(it)
    for term in it:
        answer = ("*", answer, term)
    return answer


def random_expression(rng, d, degree):
    if not degree:
        return rng.choice((0, -1000000, 1, 1000000, rng.randint(-99, 99)))

    def factor():
        x = var(rng.randrange(d))
        y = var(rng.randrange(d))
        c = rng.randint(-9, 9)
        return rng.choice((x, ("-", x, c), ("+", c, x), ("-", x, y),
                           ("+", x, ("*", c, y)), ("-", ("*", c, x), y)))

    # At most nine five-node factors, eight products and four extra nodes.
    expr = product(factor() for _ in range(degree))
    if rng.randrange(2):
        expr = (rng.choice(("+", "-")), expr, ("*", rng.randint(-20, 20), var(0)))
    return expr


def random_checks():
    rng = Random(73031)
    cases = 0
    for d in range(1, 6):
        accepted = 0
        for _ in range(400):
            independent = rng.randrange(5) == 0
            rows = []
            for i in range(d):
                weights = tuple(0 if independent else rng.choice((0, 0, 1, 1, 2, 3, 8))
                                for _ in range(i))
                rows.append((rng.randrange(5), *weights))
            bounds = tuple(rows)
            expr = random_expression(rng, d, rng.randrange(11 - d))
            try:
                expected = literal(bounds, expr)
            except TooManyPoints:
                continue
            verify(bounds, expr, expected)
            accepted += 1
            if accepted == 100:
                break
        assert accepted == 100
        cases += accepted
    return cases


def edge_checks():
    x, y, z = var(0), var(1), var(2)
    mixed = ("-", ("*", ("+", x, y), ("-", y, x)), ("*", -9, z))
    for bounds in (
        ((0,), (2, 1), (3, 2, 0)),
        ((1,), (0, 8), (9, 0, 1)),
        ((1,), (1, 8), (1, 8, 8)),
        ((3,), (4, 0), (0, 0, 0)),
        ((2,), (0, 8), (0, 8, 8)),
        ((3,), (0, 1), (0, 0, 1)),
        ((4,), (1, 2), (3, 1, 1)),
        ((3,), (3, 0), (3, 0, 0)),
    ):
        for expr in (mixed, ("-", mixed, mixed), 0, -17, ("*", y, y)):
            verify(bounds, expr, literal(bounds, expr))

    # Exercise all supported powers, including stops below the power.
    for degree in range(1, 10):
        expr = product([x] * degree)
        for n in range(14):
            verify(((n,),), expr, sum(i**degree for i in range(n)))
    for degree in range(1, 9):
        expr = product([y] * degree)
        for intercept in (0, 1, 5):
            for slope in (1, 2, 8):
                bounds = ((6,), (intercept, slope))
                verify(bounds, expr, literal(bounds, expr))

    # Every bivariate monomial, with and without a shared affine bound.
    for a in range(9):
        for b in range(9 - a):
            expr = product([1] + [x] * a + [y] * b)
            for bounds in (((4,), (2, 3)), ((2,), (1, 8)),
                           ((5,), (0, 1)), ((3,), (4, 0))):
                verify(bounds, expr, literal(bounds, expr))


def huge_checks():
    n = 10**15
    x, y = var(0), var(1)
    triangle = n * (n - 1) // 2
    squares = n * (n - 1) * (2 * n - 1) // 6

    # Consecutive ninth powers telescope.
    jump = ("-", product([("+", x, 1)] * 9), product([x] * 9))
    verify(((n,),), jump, n**9)

    # For descending indices, a falling factorial counts ordered choices
    # below the last index. Choosing the whole set determines the upper ones.
    for d in range(2, 6):
        chain = ((n,),) + tuple((0,) * i + (1,) for i in range(1, d))
        degree = 10 - d
        expr = product(("-", var(d - 1), j) for j in range(degree))
        verify(chain, expr, factorial(degree) * comb(n, 10))
        verify(chain, 1, comb(n, d))

    cube = tuple((n,) + (0,) * i for i in range(5))
    verify(cube, ("*", -1000000, product(var(i) for i in range(5))),
           -1000000 * triangle**5)
    verify(((n,), (2, 3), (7, 2, 3)), 1,
           (34 * n + 77 * triangle + 39 * squares) // 2)
    linear = ("+", ("-", ("*", 3, y), ("*", 2, x)), 5)
    verify(((n,), (n, 8)), linear,
           ((3 * n * n + 7 * n) * n + (44 * n + 56) * triangle + 160 * squares) // 2)
    verify(((n,), (n, 8), (0, 0, 0)), linear, 0)

    # Swapping x and y preserves every later stop and reverses the sign.
    symmetric = ((n,), (n, 0), (n, 8, 8), (n, 7, 7, 8), (n, 6, 6, 7, 8))
    verify(symmetric, ("*", ("-", x, y), product([var(4)] * 4)), 0)


if __name__ == "__main__":
    count = random_checks()
    edge_checks()
    huge_checks()
    print("Passed", count, "random cases, 418 focused small cases and 14 huge cases.")
