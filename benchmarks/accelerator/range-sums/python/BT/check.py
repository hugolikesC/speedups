"""Independent enumeration, integer coefficient identities and large exact cases."""

from math import comb, factorial
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve, _moment, _series


def check_moments():
    # Check the entire polynomial identity S(x+1)-S(x) = x**r.
    for r in range(10):
        coeffs, denominator = _series(r)
        assert len(coeffs) == r + 1 and denominator > 0
        for k in range(r + 1):
            actual = sum(c * comb(j, k) for j, c in enumerate(coeffs, 1) if j > k)
            assert actual == (denominator if k == r else 0)
        for n in range(13):
            assert _moment(n, r) == sum(i**r for i in range(n))


def value(expr, indices):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return indices[expr[1]]
    op, left, right = expr
    a, b = value(left, indices), value(right, indices)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    assert op == "*"
    return a * b


def direct(bounds, expr):
    budget = 1500
    visited = 0

    def walk(prefix):
        nonlocal visited
        visited += 1
        assert visited <= budget
        if len(prefix) == len(bounds):
            return value(expr, prefix)
        row = bounds[len(prefix)]
        stop = row[0]
        for i, x in enumerate(prefix):
            stop += row[i + 1] * x
        total = 0
        for index in range(stop):
            total += walk(prefix + (index,))
        return total

    return walk(())


def small_enough(bounds):
    # Bound every prefix level, including branches ending in an empty loop.
    sizes = []
    work = width = 1
    for row in bounds:
        limit = row[0] + sum(a * b for a, b in zip(row[1:], sizes))
        if limit == 0:
            break
        width *= limit
        work += width
        if work > 1500:
            return False
        sizes.append(limit - 1)
    return True


def shape(expr, d):
    if type(expr) is int:
        assert abs(expr) <= 1000000
        return 1, 1, 0
    if expr[0] == "var":
        assert 0 <= expr[1] < d
        return 1, 1, 1
    op, a, b = expr
    n, h, x = shape(a, d)
    m, g, y = shape(b, d)
    assert op in ("+", "-", "*")
    return n + m + 1, max(h, g) + 1, x + y if op == "*" else max(x, y)


def check(bounds, expr, expected=None):
    d = len(bounds)
    assert 1 <= d <= 5
    for i, row in enumerate(bounds):
        assert len(row) == i + 1 and 0 <= row[0] <= 10**15
        assert all(0 <= c <= 8 for c in row[1:])
    nodes, height, degree = shape(expr, d)
    assert nodes <= 63 and height <= 24 and degree + d <= 10
    if expected is None:
        assert small_enough(bounds)
        expected = direct(bounds, expr)
    actual = solve(bounds, expr)
    assert type(actual) is int and actual == expected, (bounds, expr, expected, actual)


def random_expr(rng, d, degree, levels):
    if not degree:
        return rng.choice((-1000000, -3, 0, 1, 2, 1000000))
    if not levels or rng.randrange(5) == 0:
        if rng.randrange(5):
            return "var", rng.randrange(d)
        return rng.randint(-6, 6)
    op = rng.choice(("+", "-", "*", "*"))
    x = y = degree
    if op == "*":
        x = rng.randrange(degree + 1)
        y = degree - x
    return op, random_expr(rng, d, x, levels - 1), random_expr(rng, d, y, levels - 1)


def random_tests():
    rng = Random(767431)
    accepted = [0] * 5
    for trial in range(850):
        d = 1 + trial % 5
        rows = []
        mode = trial % 7
        for i in range(d):
            weights = [0] * i
            if i and mode in (1, 2, 3):
                weights[rng.randrange(i)] = 1
            elif i and mode >= 4:
                weights = [rng.choice((0, 0, 0, 1, 1, 2, 8)) for _ in range(i)]
            start = rng.randrange(4) if mode or i else rng.randint(1, 4)
            if i == 0 and trial % 9:
                start = rng.randint(1, 4)
            rows.append((start, *weights))
        bounds = tuple(rows)
        if not small_enough(bounds):
            continue
        expr = random_expr(rng, d, 10 - d, 4)
        if trial % 17 == 0:
            expr = ("-", expr, expr)
        elif trial % 11 == 0:
            x = ("var", rng.randrange(d))
            expr = ("-", ("*", x, x), ("*", 9, x))
        check(bounds, expr)
        accepted[d - 1] += 1
    assert sum(accepted) >= 360 and min(accepted) >= 30
    return sum(accepted)


def falling(x, length):
    result = x
    for i in range(1, length):
        result = ("*", result, ("-", x, i))
    return result


def targeted():
    x, y, z = ("var", 0), ("var", 1), ("var", 2)
    for k in range(1, 9):
        term = falling(y, k)
        for base, coeff in ((0, 1), (1, 1), (2, 1), (1, 8), (4, 0)):
            check(((5,), (base, coeff)), term)
    expr = ("*", ("-", y, x), ("+", z, ("*", x, y)))
    for bounds in (
        ((0,), (1, 1), (1, 1, 1)),
        ((1,), (0, 8), (4, 2, 2)),
        ((3,), (3, 0), (0, 0, 0)),
        ((3,), (4, 1), (0, 3, 2)),
        ((4,), (2, 0), (3, 0, 0)),
    ):
        check(bounds, expr)
    check(((3,), (2, 2)), ("-", ("*", x, y), ("*", y, x)))
    check(((3,), (1, 4), (0, 3, 1)), ("*", -4, ("+", x, z)))
    check(((1,), (1, 8), (1, 8, 8)), ("-", z, 500))
    # Dense 5th power with every index present. Some row thresholds
    # depend on more than one previous choice.
    linear = ("+", ("+", x, y), ("+", z, ("+", ("var", 3), ("var", 4))))
    dense = linear
    for _ in range(4):
        dense = ("*", dense, linear)
    check(((2,), (1, 1), (1, 1, 1), (1, 1, 0, 1), (1, 0, 1, 1, 1)), dense)
    # Independent signed coefficients exercise the fused last two ranges.
    for slope in range(9):
        for start in range(4):
            check(((7,), (start, slope)), ("-", ("+", x, ("*", -3, y)), 7))


def huge_tests():
    n = 10**15
    x, y, z = ("var", 0), ("var", 1), ("var", 2)
    independent = tuple((n,) + (0,) * i for i in range(5))
    check(independent, -7, -7 * n**5)
    check(((n,),), falling(x, 9), factorial(9) * comb(n, 10))
    check(((n,), (0, 1)), ("-", x, y), comb(n + 1, 3))
    check(((n,), (2, 1)), falling(y, 8), factorial(8) * comb(n + 2, 10))
    # Five descending indices with one extra choice up to the smallest.
    descending = ((n,), (0, 1), (0, 0, 1), (0, 0, 0, 1), (0, 0, 0, 0, 1))
    check(descending, ("+", ("var", 4), 1), comb(n + 1, 6))
    # z contributes one for each unordered pair below a mixed affine stop.
    # Split those pairs across blocks of lengths n, 8*x and 3*y.
    s1 = comb(n, 2)
    s2 = n * (n - 1) * (2 * n - 1) // 6
    within = n * n * s1 + n * ((64 + 9) * s2 - 11 * s1) // 2
    across = 11 * n * n * s1 + 24 * s1 * s1
    check(((n,), (n, 0), (n, 8, 3)), z, within + across)
    check(((1,), (0, 8), (n, 3, 2)), z, 0)


if __name__ == "__main__":
    check_moments()
    targeted()
    count = random_tests()
    huge_tests()
    print(count, "random cases, coefficient identities, targeted cases and seven huge sums passed.")
