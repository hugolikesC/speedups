"""Direct bounded enumeration, exact coefficient checks and large identities."""

from math import comb
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import _moment, _powers, solve


def value(expr, point):
    if type(expr) is int:
        return expr
    op, a = expr[:2]
    if op == "var":
        return point[a]
    left = value(a, point)
    right = value(expr[2], point)
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    return left * right


def exhaustive(bounds, expr):
    # Count every prefix, including those with no valid descendants.
    budget = 1200

    def visit(point):
        nonlocal budget
        if len(point) == len(bounds):
            return value(expr, point)
        row = bounds[len(point)]
        stop = row[0] + sum(a*x for a, x in zip(row[1:], point))
        budget -= stop
        if budget < 0:
            raise AssertionError("oracle visit limit exceeded")
        return sum(visit(point + (x,)) for x in range(stop))

    return visit(())


def check(bounds, expr, expected=None):
    if expected is None:
        expected = exhaustive(bounds, expr)
    actual = solve(bounds, expr)
    assert type(actual) is int and actual == expected, (bounds, expr, actual, expected)


def identity_checks():
    # Check S_p(0) = 0 and S_p(n+1) - S_p(n) = 2520*n**p coefficient by
    # coefficient. This proves the exact scaled identity at every stop.
    assert len(_powers()) == 10
    for p, row in enumerate(_powers()):
        assert len(row) == p + 2 and row[0] == 0
        for k in range(p + 1):
            delta = sum(row[j] * comb(j, k) for j in range(k + 1, len(row)))
            assert delta == 2520 * int(k == p)
        for n in range(13):
            assert _moment(n, p) == sum(i**p for i in range(n))


def power(expr, p):
    if not p:
        return 1
    result = expr
    for _ in range(p - 1):
        result = ("*", result, expr)
    return result


def small_examples():
    x, y, z, u, v = (("var", i) for i in range(5))
    for p in range(10):
        check(((7,),), power(x, p))
    for p in range(9):
        for bias, slope in ((0, 1), (1, 1), (2, 1), (0, 8), (1, 3), (4, 8)):
            check(((6,), (bias, slope)), power(y, p))
    for p in range(8):
        check(((3,), (2, 0), (3, 8, 4)), power(z, p))
    check(((0,),), -1)
    check(((1,), (1, 8), (1, 5, 7)), ("-", 13, ("*", x, ("+", y, z))))
    check(((1,), (1, 8), (0, 7, 7)), -11)
    check(((1,), (2, 3), (0, 8, 4)), ("+", y, z))
    check(((6,), (0, 0), (99, 1, 2)), 4)
    check(((4,), (0, 1), (1, 2, 0)), ("-", ("*", x, y), ("*", y, x)))
    check(((7,), (1, 1)), ("-", ("*", 2, y), x))
    check(((3,), (2, 1), (2, 0, 1)), -17)
    check(((3,), (1, 0), (4, 0, 1)), ("*", y, z))
    dense = ("+", ("+", x, y), ("+", z, ("+", u, v)))
    check(((2,), (1, 1), (0, 1, 1), (0, 1, 1, 1), (0, 1, 1, 1, 1)), power(dense, 5))
    deep = x
    for _ in range(23):
        deep = ("-", -10**6, deep)
    check(((3,),), deep)


def upper_visits(bounds):
    # Each maximum bounds the corresponding index for all earlier choices.
    maxima = []
    width = 1
    visits = 0
    for row in bounds:
        stop = row[0] + sum(v*m for v, m in zip(row[1:], maxima))
        if not stop:
            break
        maxima.append(stop - 1)
        width *= stop
        visits += width
    return visits


def random_case(rng, i):
    d = rng.randint(1, 5)
    for _ in range(12):
        rows = []
        for j in range(d):
            if i % 7 == 0:
                row = (rng.randint(1, 3),) + (0,) * j
            elif j and i % 7 == 1:
                row = (rng.randrange(3),) + (0,) * (j - 1) + (1,)
            elif j and i % 7 == 2:
                row = (rng.randrange(4),) + tuple(rng.randrange(9) for _ in range(j))
            else:
                row = (rng.randint(1 if not j else 0, 3),) + tuple(
                    rng.choice((0, 0, 1, 1, 2)) for _ in range(j))
            rows.append(row)
        bounds = tuple(rows)
        if upper_visits(bounds) <= 1200:
            break
    else:
        bounds = tuple((2,) + (0,) * j for j in range(d))
    if i % 17 == 0:
        k = rng.randrange(d)
        bounds = bounds[:k] + ((0,) * (k + 1),) + bounds[k+1:]

    def variable():
        return ("var", rng.randrange(d))

    def tree(degree, levels):
        if not degree or not levels or rng.randrange(5) == 0:
            if degree and rng.randrange(3):
                return variable()
            return rng.choice((-10**6, -7, -1, 0, 1, 13, 10**6))
        op = rng.choice(("+", "-", "*", "*"))
        if op == "*":
            k = rng.randint(0, degree)
            return op, tree(k, levels - 1), tree(degree - k, levels - 1)
        return op, tree(degree, levels - 1), tree(degree, levels - 1)

    x = variable()
    if i % 13 == 0:
        expr = power(x, 10 - d)
    elif i % 13 == 1:
        expr = ("-", ("*", x, x), ("*", x, x))
    elif i % 13 == 2:
        expr = rng.randint(-100, 100)
    else:
        expr = tree(10 - d, 5)
    return bounds, expr


def large_examples():
    x, y, z, _, v = (("var", i) for i in range(5))
    n = 10**15
    m = n - 93
    # Telescoping differences of ninth powers.
    check(((n,),), ("-", power(("+", x, 1), 9), power(x, 9)), n**9)
    # Each ordered pair i > j contributes its separation.
    check(((n,), (0, 1)), ("-", x, y), (n-1)*n*(n+1)//6)
    # The first K odd numbers sum to K squared. Expand K = n + 8*x + 7*y.
    sx, sy = n*(n-1)//2, m*(m-1)//2
    xx, yy = sx*(2*n-1)//3, sy*(2*m-1)//3
    expected = (n*n*n*m + 2*n*(8*sx*m + 7*sy*n)
                + 64*xx*m + 49*yy*n + 112*sx*sy)
    check(((n,), (m, 0), (n, 8, 7)), ("+", ("*", 2, z), 1), expected)
    # A decreasing chain of five positions. The falling factorial counts
    # five more distinct positions below the last, in any of 120 orders.
    chain = tuple((n,) if not i else (0,) * i + (1,) for i in range(5))
    falling = v
    for j in range(1, 5):
        falling = ("*", falling, ("-", v, j))
    check(chain, falling, 120 * comb(n, 10))
    # Independent signed sum with two unused dimensions.
    rect = tuple((n,) + (0,) * i for i in range(5))
    expr = ("*", ("*", -3, power(("-", x, y), 2)), z)
    check(rect, expr, -6 * (n*xx - sx*sx) * sx * n*n)
    # The innermost loop is always empty even with a huge outer range.
    check(((n,), (1, 0), (0, 0, 8)), ("+", z, x), 0)
    # Repeated binomial summation over a shifted triangular range.
    falling = y
    for j in range(1, 8):
        falling = ("*", falling, ("-", y, j))
    check(((n,), (2, 1)), falling, 40320 * comb(n + 2, 10))
    # Summing 7! C(z,7) first over z, then y, then x gives four endpoints.
    a = n - 137
    falling = z
    for j in range(1, 7):
        falling = ("*", falling, ("-", z, j))
    endpoints = comb(a+n+m, 10) - comb(a+m, 10) - comb(a+n, 10) + comb(a, 10)
    check(((n,), (m, 0), (a, 1, 1)), falling, 5040 * endpoints)


if __name__ == "__main__":
    identity_checks()
    small_examples()
    rng = Random(35041)
    for i in range(720):
        check(*random_case(rng, i))
    large_examples()
    print("Passed power identities, targeted examples, 720 random queries and eight large identities")
