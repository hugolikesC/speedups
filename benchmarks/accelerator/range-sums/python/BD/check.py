"""Small exhaustive sums and large identities for the nested range solver."""

from math import comb, factorial
from operator import add, mul, sub
import os
from random import Random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from candidate import _SUMS, _moment, solve


def literal(bounds, expr):
    """Execute the loops with a shared cap, including incomplete prefixes."""
    operations = {"+": add, "-": sub, "*": mul}
    left = 1024
    indices = []

    def evaluate(node):
        if type(node) is int:
            return node
        if node[0] == "var":
            return indices[node[1]]
        return operations[node[0]](evaluate(node[1]), evaluate(node[2]))

    def visit():
        nonlocal left
        if len(indices) == len(bounds):
            return evaluate(expr)
        row = bounds[len(indices)]
        stop = row[0]
        for j, x in enumerate(indices):
            stop += row[j + 1] * x
        left -= stop
        assert left >= 0
        total = 0
        for i in range(stop):
            indices.append(i)
            total += visit()
            indices.pop()
        return total

    return visit()


def check(bounds, expr, expected=None):
    if expected is None:
        expected = literal(bounds, expr)
    actual = solve(bounds, expr)
    assert type(actual) is int and actual == expected, (bounds, expr, actual, expected)


def expression(rng, d, degree, height):
    if not height or rng.randrange(6) == 0:
        if degree and rng.randrange(4):
            return ("var", rng.randrange(d))
        return rng.randint(-15, 15)
    op = rng.choice(("+", "-", "*"))
    a = b = degree
    if op == "*":
        a = rng.randrange(degree + 1)
        b -= a
    return (op, expression(rng, d, a, height - 1),
            expression(rng, d, b, height - 1))


def tiny_bounds(rng, d, mode):
    rows = []
    maxima = []
    width = 1
    for i in range(d):
        constant = rng.randrange(1, 4)
        weights = [0] * i
        if i and mode in (1, 2, 3):
            weights[rng.randrange(i)] = 1
            constant = mode - 1
        if i and mode == 4:
            weights = [rng.randrange(3) for _ in range(i)]
            constant = rng.randrange(4)
        if mode == 5:
            constant = rng.randrange(4)
            weights = [rng.randrange(9) for _ in range(i)]
        stop = constant + sum(c * m for c, m in zip(weights, maxima))
        # At most 200 prefixes at each of the five levels.
        if width * stop > 200:
            constant = stop = 1
            weights = [0] * i
        width *= stop
        maxima.append(max(0, stop - 1))
        rows.append((constant, *weights))
    return tuple(rows)


def falling(x, p):
    result = x
    for k in range(1, p):
        result = ("*", result, ("-", x, k))
    return result


def power(x, p):
    result = x
    for _ in range(p - 1):
        result = ("*", result, x)
    return result


def small_cases():
    rng = Random(5860025)
    for d in range(1, 6):
        for mode in range(6):
            for _ in range(20):
                check(tiny_bounds(rng, d, mode), expression(rng, d, 10 - d, 5))

    x, y = ("var", 0), ("var", 1)
    product = ("*", ("+", x, y), ("-", x, y))
    cancellation = ("-", product, ("-", ("*", x, x), ("*", y, y)))
    for bounds in (((0,), (4, 1)), ((3,), (0, 0)), ((1,), (0, 8)),
                   ((3,), (3, 0)), ((4,), (0, 2)), ((3,), (8, 8))):
        for expr in (0, -1000000, cancellation, ("*", product, product),
                     ("-", ("*", -3, y), x), ("*", cancellation, product)):
            check(bounds, expr)

    for p in range(10):
        for n in range(30):
            expected = sum(i**p for i in range(n))
            assert _moment(n, p) == expected
            if p < 9:
                assert sum(c * n**k for k, c in _SUMS[p]) == 2520 * expected
    for p in range(1, 9):
        for offset in range(4):
            check(((8,), (offset, 1)), falling(y, p))
        check(((6,), (2, 8)), falling(y, p))

    single = tuple((1,) + (8,) * i for i in range(5))
    deep = ("*", ("-", ("var", 4), 13), ("+", x, -2))
    for k in range(20):
        deep = ("-", k, deep)
    check(single, deep)
    check(single[:-1] + ((0, 8, 8, 8, 8),), deep)
    check(((1,), (2, 8), (0, 7, 1)), ("+", -9, ("var", 2)))
    check(((3,),), -19)


def large_cases():
    n = 10**15
    x, y, z, w, v = (("var", i) for i in range(5))
    # A falling factorial counts ordered choices of distinct smaller indices.
    check(((n,),), falling(x, 9), factorial(9) * comb(n, 10))
    check(((n,), (2, 1)), falling(y, 8), factorial(8) * comb(n + 2, 10))
    strict = ((n,), (0, 1), (0, 0, 1), (0, 0, 0, 1), (0, 0, 0, 0, 1))
    check(strict, falling(v, 5), factorial(5) * comb(n, 10))
    weak = ((n,),) + tuple((1,) + row[1:] for row in strict[1:])
    check(weak, -19, -19 * comb(n + 4, 5))

    box = tuple((n,) + (0,) * i for i in range(5))
    pairs = n * (n - 1) // 2
    check(box, ("*", ("-", x, 7), ("+", z, w)), (pairs - 7 * n) * 2 * pairs * n**3)
    check(((n,), (n, 0), (n, 8, 7)), 1, n**3 + 15 * n * pairs)
    check(((1,), (n, 0), (0, 8, 0), (n, 8, 8, 8)), 1000000, 0)

    # For the last stop s, summing 2*v + 1 - s gives s**2 - s**2.
    dense = ((n,), (n, 8), (n, 4, 7), (n, 1, 5, 3), (13, 8, 3, 5, 4))
    stop = 13
    for index, weight in zip((x, y, z, w), dense[-1][1:]):
        stop = ("+", stop, ("*", weight, index))
    zero = ("-", ("+", ("*", 2, v), 1), stop)
    check(dense, ("*", zero, falling(w, 4)), 0)

    # Consecutive powers telescope to the inner stop raised to that power.
    difference = ("-", power(("+", z, 1), 7), power(z, 7))
    check(((7,), (9, 0), (n, 8, 7)), difference,
          sum((n + 8*a + 7*b)**7 for a in range(7) for b in range(9)))
    difference = ("-", power(("+", v, 1), 5), power(v, 5))
    check(((2,), (2, 0), (2, 0, 0), (2, 0, 0, 0), (n, 8, 5, 1, 3)), difference,
          sum((n + 8*a + 5*b + c + 3*d)**5 for a in range(2) for b in range(2)
              for c in range(2) for d in range(2)))

    # All 252 possible monomials occur. Write t**5 in falling factorials.
    # Each box sum undoes one forward difference of binomial coefficients.
    base = 13
    for var in (x, y, z, w, v):
        base = ("+", base, var)
    full = power(base, 5)
    check(((2,), (1, 1), (1, 1, 1), (1, 0, 1, 0), (0, 0, 0, 1, 1)), full)
    expected = 0
    for j, weight in enumerate((1, 15, 25, 10, 1), 1):
        corners = sum((-1)**(5 - k) * comb(5, k) * comb(13 + k*n, j + 5)
                      for k in range(6))
        expected += weight * factorial(j) * corners
    check(box, full, expected)


if __name__ == "__main__":
    small_cases()
    large_cases()
    print("Passed 600 random cases, targeted small sums and eleven large identities")
