"""Small literal loops, power-sum identities and independent large answers."""

import sys
from math import comb, factorial
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import _rules, solve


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


def exhaust(bounds, expr):
    # Cap all prefix visits, including branches that eventually become empty.
    remaining = 1500
    point = []

    def loop(i):
        nonlocal remaining
        if i == len(bounds):
            return evaluate(expr, point)
        row = bounds[i]
        stop = row[0] + sum(row[j + 1] * x for j, x in enumerate(point))
        if stop > remaining:
            raise AssertionError("tiny oracle budget exceeded")
        remaining -= stop
        total = 0
        for x in range(stop):
            point.append(x)
            total += loop(i + 1)
            point.pop()
        return total

    return loop(0)


def shape(expr, d):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 0
    if expr[0] == "var":
        assert 0 <= expr[1] < d
        return 1, 1, 1
    a, b, c = shape(expr[1], d)
    x, y, z = shape(expr[2], d)
    return 1 + a + x, 1 + max(b, y), c + z if expr[0] == "*" else max(c, z)


def check(bounds, expr, expected=None):
    d = len(bounds)
    assert 1 <= d <= 5
    for i, row in enumerate(bounds):
        assert len(row) == i + 1 and 0 <= row[0] <= 10**15
        assert all(0 <= v <= 8 for v in row[1:])
    nodes, depth, degree = shape(expr, d)
    assert nodes <= 63 and depth <= 24 and degree + d <= 10
    if expected is None:
        expected = exhaust(bounds, expr)
    actual = solve(bounds, expr)
    assert type(actual) is int and actual == expected, (bounds, expr, actual, expected)


def verify_rules():
    # Compare coefficients in P(t+1) - P(t) with D*t**e. Together with
    # P(0) = 0 this certifies the sum for every nonnegative integer stop.
    rules = _rules()
    assert len(rules) == 10
    for e, (denominator, pairs) in enumerate(rules):
        assert denominator > 0 and all(1 <= j <= e + 1 for j, _ in pairs)
        for k in range(e + 1):
            coefficient = sum(c * comb(j, k) for j, c in pairs if k < j)
            assert coefficient == (denominator if k == e else 0)


def small_bounds(rng, d, independent):
    # Keep the product of the per-loop maximum lengths at most 256.
    maxima = []
    rows = []
    room = 256
    for i in range(d):
        constant = rng.randint(0 if i else 1, min(4, room))
        slopes = [0] * i
        stop = constant
        if not independent:
            order = list(range(i))
            rng.shuffle(order)
            for j in order:
                max_slope = min(8, (room - stop) // maxima[j]) if maxima[j] else 8
                slopes[j] = rng.randint(0, max_slope)
                stop += slopes[j] * maxima[j]
        if not stop:
            constant = stop = 1
        rows.append((constant, *slopes))
        maxima.append(stop - 1)
        room //= stop
    return tuple(rows)


def random_expr(rng, d, degree, depth):
    if not depth or rng.randrange(5) == 0:
        if not degree or rng.randrange(4) == 0:
            return rng.choice((-1_000_000, -9, -1, 0, 2, 7, 1_000_000))
        return ("var", rng.randrange(d))
    op = rng.choice(("+", "-", "*", "*"))
    left = rng.randint(0, degree) if op == "*" else degree
    right = degree - left if op == "*" else degree
    return (op, random_expr(rng, d, left, depth - 1),
            random_expr(rng, d, right, depth - 1))


def random_cases():
    rng = Random(139075)
    for trial in range(640):
        d = rng.randint(1, 5)
        bounds = small_bounds(rng, d, trial % 6 == 0)
        if trial % 23 == 0:
            i = rng.randrange(d)
            bounds = bounds[:i] + ((0,) * (i + 1),) + bounds[i + 1:]
        expr = random_expr(rng, d, 10 - d, 4)
        if trial % 19 == 0:
            expr = ("-", expr, expr)
        elif trial % 17 == 0:
            v = ("var", rng.randrange(d))
            expr = ("*", ("+", v, 4), ("-", v, 3))
        check(bounds, expr)


def falling(x, degree):
    value = x
    for i in range(1, degree):
        value = ("*", value, ("-", x, i))
    return value


def boundaries():
    x, y, z = ("var", 0), ("var", 1), ("var", 2)
    check(((0,),), -3)
    check(((2,), (0, 1), (1, 0, 8)), ("+", 3, y))
    check(((4,), (1, 0), (0, 0, 8)), x)
    check(((4,), (0, 1), (1, 1, 1)), ("-", ("*", x, z), ("*", z, x)))
    check(((5,), (2, 1)), 0)
    check(((1,), (1, 8), (1, 7, 3)), ("-", -7, ("*", x, z)))
    check(((4,), (0, 8)), ("-", x, 4))
    check(((4,), (2, 1), (3, 1, 2)), x)
    # All 126 monomials of degree five in five positions survive expansion.
    linear = ("+", ("+", x, y), ("+", z, ("+", ("var", 3), ("var", 4))))
    dense = linear
    for _ in range(4):
        dense = ("*", linear, dense)
    check(((2,), (1, 1), (0, 1, 1), (0, 1, 1, 1), (0, 1, 1, 1, 1)), dense)
    power = 1
    for e in range(9):
        for slope in range(1, 9):
            for offset in (0, 1, 3):
                check(((3,), (offset, slope)), power)
        power = ("*", power, y)
    deep = x
    for _ in range(23):
        deep = ("-", -3, deep)
    check(((7,),), deep)
    wide = x
    for _ in range(5):
        wide = ("+", wide, wide)
    check(((3,), (2, 4)), wide)


def huge_cases():
    n = 10**15
    x, y, z = ("var", 0), ("var", 1), ("var", 2)
    # A falling factorial of order nine counts ordered sets below x.
    check(((n,),), falling(x, 9), factorial(9) * comb(n, 10))

    # Five strictly decreasing indices followed by five distinct smaller
    # labels choose ten distinct positions, with the last five permutable.
    strict = ((n,), (0, 1), (0, 0, 1), (0, 0, 0, 1), (0, 0, 0, 0, 1))
    check(strict, falling(("var", 4), 5), factorial(5) * comb(n, 10))
    weak = ((n,), (1, 1), (1, 0, 1), (1, 0, 0, 1), (1, 0, 0, 0, 1))
    check(weak, -13, -13 * comb(n + 4, 5))

    # The first B odd numbers sum to B squared. Expand (n + 8x + 3y)^2.
    first = n * (n - 1) // 2
    second = n * (n - 1) * (2 * n - 1) // 6
    expected = n**4 + 22 * n**2 * first + 73 * n * second + 48 * first**2
    check(((n,), (n, 0), (n, 8, 3)), ("+", ("*", 2, z), 1), expected)

    # Sum of all pairwise squared distances, weighted on a third axis.
    diff = ("-", x, y)
    box = ((n,), (n, 0), (n, 0, 0))
    check(box, ("*", ("*", diff, diff), ("-", ("*", 2, z), 3)),
          n**2 * (n**2 - 1) // 6 * n * (n - 4))
    check(box, ("*", diff, ("*", diff, diff)), 0)

    # For each fixed prefix of four positions with sum s, replacing the
    # last position t by s-t negates (2t-s)**5. Only the added one remains.
    prefix_sum = ("+", ("+", x, y), ("+", z, ("var", 3)))
    centered = ("-", ("*", 2, ("var", 4)), prefix_sum)
    odd = centered
    for _ in range(4):
        odd = ("*", odd, centered)
    check(box + ((n, 0, 0, 0), (1, 1, 1, 1, 1)), ("+", odd, 1),
          n**4 * (2 * n - 1))


if __name__ == "__main__":
    verify_rules()
    random_cases()
    boundaries()
    huge_cases()
    print("Verified power identities, 640 random cases, boundaries and seven huge formulas.")
