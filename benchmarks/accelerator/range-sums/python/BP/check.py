"""Finite polynomial certificates, capped direct sums and huge identities."""

from math import comb, factorial
from os.path import abspath, dirname
from random import Random
import sys

sys.path.insert(0, dirname(abspath(__file__)))
from candidate import _moments, _sums, solve


def variable(i):
    return ("var", i)


def product(factors):
    if len(factors) == 1:
        return factors[0]
    mid = len(factors) // 2
    return "*", product(factors[:mid]), product(factors[mid:])


def tree_shape(expr, d):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 0
    if expr[0] == "var":
        assert 0 <= expr[1] < d
        return 1, 1, 1
    op, left, right = expr
    assert op in ("+", "-", "*")
    n, height, a = tree_shape(left, d)
    m, depth, b = tree_shape(right, d)
    return n + m + 1, 1 + max(height, depth), a + b if op == "*" else max(a, b)


def evaluate(expr, point):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return point[expr[1]]
    op, left, right = expr
    a = evaluate(left, point)
    b = evaluate(right, point)
    if op == "*":
        return a * b
    return a + b if op == "+" else a - b


class TooManyPositions(Exception):
    pass


def exhaustive(bounds, expr):
    remaining = 600

    def visit(prefix):
        nonlocal remaining
        if len(prefix) == len(bounds):
            return evaluate(expr, prefix)
        coefficients = bounds[len(prefix)]
        count = coefficients[0]
        for j, x in enumerate(prefix):
            count += coefficients[j + 1] * x
        remaining -= count
        if remaining < 0:
            raise TooManyPositions
        total = 0
        for x in range(count):
            total += visit(prefix + (x,))
        return total

    return visit(())


def compare(bounds, expr, expected=None):
    assert 1 <= len(bounds) <= 5
    for i, row in enumerate(bounds):
        assert len(row) == i + 1 and 0 <= row[0] <= 10**15
        assert all(0 <= c <= 8 for c in row[1:])
    size, depth, degree = tree_shape(expr, len(bounds))
    assert size <= 63 and depth <= 24 and degree + len(bounds) <= 10
    if expected is None:
        expected = exhaustive(bounds, expr)
    actual = solve(bounds, expr)
    assert type(actual) is int and actual == expected, (bounds, expr, actual, expected)


def certificates():
    # By the binomial theorem the coefficient of n**j in (n+1)**p - n**p
    # is comb(p,j) for j < p. Check every coefficient, without sampling.
    rows = _sums()
    assert len(rows) == 10
    for r, row in enumerate(rows):
        assert all(1 <= p <= r + 1 for p, _ in row)
        for j in range(r + 1):
            coefficient = sum(w * comb(p, j) for p, w in row if p > j)
            assert coefficient == (2520 if j == r else 0)
    for n in (*range(12), 10**15 - 7, 10**15):
        for r in range(10):
            values = _moments(n, r)
            assert len(values) == r + 1
            for i, value in enumerate(values):
                assert 2520 * value == sum(w * n**j for j, w in rows[i])
                if n < 12:
                    assert value == sum(x**i for x in range(n))


def random_cases():
    rng = Random(362718)

    def formula(d, degree, depth):
        if depth == 0 or rng.randrange(5) == 0:
            if degree and rng.randrange(4):
                return variable(rng.randrange(d))
            return rng.choice((-1_000_000, -5, -1, 0, 2, 6, 1_000_000))
        op = rng.choice(("+", "-", "*", "*"))
        a = b = degree
        if op == "*":
            a = rng.randint(0, degree)
            b -= a
        return (op, formula(d, a, depth - 1), formula(d, b, depth - 1))

    checked = 0
    for i in range(700):
        d = i % 5 + 1
        rows = []
        for j in range(d):
            base = rng.randint(0, 4)
            if j == 0 and i % 17:
                base = rng.randint(1, 4)
            if i % 7 == 0:
                slopes = (0,) * j
            elif i % 7 == 1 and j:
                slopes = (0,) * (j - 1) + (1,)
            else:
                slopes = tuple(rng.choice((0, 0, 0, 1, 2, 3, 8)) for _ in range(j))
            rows.append((base,) + slopes)
        if i % 11 == 0:
            expr = product([variable(d - 1)] * (10 - d))
        else:
            expr = formula(d, 10 - d, 5)
        try:
            compare(tuple(rows), expr)
        except TooManyPositions:
            continue
        checked += 1
    assert checked >= 360
    return checked


def boundaries():
    x, y, z = map(variable, range(3))
    for base in (0, 1, 2, 7):
        for slope in (0, 1, 2, 8):
            for power in range(1, 9):
                expr = product([("-", y, x)] * power)
                compare(((4,), (base, slope)), expr)
    compare(((3,), (1, 1), (1, 2, 3)), product([("-", z, ("+", x, y))] * 7))
    compare(((1,), (3, 8), (0, 8, 1)), ("+", x, ("*", y, z)))
    compare(((1,), (1, 8), (1, 8, 8)), ("-", -23, ("+", y, z)))
    compare(((1,), (0, 8), (7, 7, 8)), -6)
    compare(((0,),), 1)
    compare(((5,), (0, 0)), 2)
    compare(((4,), (4, 0)), ("-", ("*", x, y), ("*", y, x)))
    compare(((4,), (2, 3)), 0)
    # All 252 monomials of degree at most five occur before elimination.
    linear = 1
    for j in range(5):
        linear = ("+", linear, variable(j))
    dense = tuple((2,) if not i else (1,) * (i + 1) for i in range(5))
    compare(dense, product([linear] * 5))
    compare(dense, product([-1_000_000] * 31 + [999_999]))
    # A centered inner sum cancels for every prefix, including zero stops.
    centered = ((3,), (2, 1), (1, 0, 1), (0, 1, 1, 1))
    compare(centered, ("-", ("+", ("*", 2, variable(3)), 1), ("+", x, ("+", y, z))))
    compare(centered, product([("-", variable(3), y)] * 6))
    deep = x
    for j in range(23):
        deep = ("-", j - 7, deep)
    assert tree_shape(deep, 1)[1] == 24
    compare(((6,),), deep)
    wide = x
    for _ in range(5):
        wide = ("+", wide, wide)
    assert tree_shape(wide, 1)[0] == 63
    compare(((6,),), wide)


def huge():
    n = 10**15
    x, y, z = map(variable, range(3))
    triangle = n * (n - 1) // 2
    squares = n * (n - 1) * (2*n - 1) // 6
    # Telescoping ninth powers.
    compare(((n,),), ("-", product([("+", x, 1)] * 9), product([x] * 9)), n**9)
    # Strict and weak chains count subsets and multisets respectively.
    strict = ((n,), (0, 1), (0, 0, 1), (0, 0, 0, 1), (0, 0, 0, 0, 1))
    weak = ((n,), (1, 1), (1, 0, 1), (1, 0, 0, 1), (1, 0, 0, 0, 1))
    compare(strict, 1, comb(n, 5))
    compare(weak, ("+", variable(4), 1), comb(n + 5, 6))
    # A falling factorial counts ordered choices from the smaller positions.
    falling = product([("-", y, j) for j in range(8)])
    for extra in (0, 1, 2):
        compare(((n,), (extra, 1)), falling, factorial(8) * comb(n + extra, 10))
    # Odd numbers below an affine stop sum to its square.
    expected = n**4 + 26*n*n*triangle + 89*n*squares + 80*triangle**2
    compare(((n,), (n, 0), (n, 8, 5)), ("+", ("*", 2, z), 1), expected)
    compare(tuple((n,) + (0,) * j for j in range(5)),
            product([-1] + [variable(j) for j in range(5)]), -(triangle**5))
    compare(((n,), (2, 1)), ("-", ("*", 2, y), ("+", x, 1)), 0)
    compare(((n,), (0, 0), (n, 8, 8)), ("+", x, z), 0)


if __name__ == "__main__":
    certificates()
    checked = random_cases()
    boundaries()
    huge()
    print("Passed coefficient identities,", checked, "capped random cases, boundaries and ten large sums.")
