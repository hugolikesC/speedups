"""Independent capped enumeration, polynomial identities and large exact sums."""

from math import comb
from operator import add, mul, sub
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import _series, solve


class TooLarge(Exception):
    pass


def exhaustive(bounds, expr):
    operators = {"+": add, "-": sub, "*": mul}
    budget = 512

    def evaluate(node, point):
        if type(node) is int:
            return node
        if node[0] == "var":
            return point[node[1]]
        op, left, right = node
        return operators[op](evaluate(left, point), evaluate(right, point))

    def walk(point):
        nonlocal budget
        if len(point) == len(bounds):
            return evaluate(expr, point)
        row = bounds[len(point)]
        stop = row[0] + sum(x*y for x, y in zip(point, row[1:]))
        budget -= stop
        if budget < 0:
            raise TooLarge
        return sum(walk(point + (j,)) for j in range(stop))

    return walk(())


def power(expr, exponent):
    if exponent == 0:
        return 1
    result = expr
    for _ in range(exponent - 1):
        result = ("*", result, expr)
    return result


def check(bounds, expr, expected=None):
    if expected is None:
        expected = exhaustive(bounds, expr)
    actual = solve(bounds, expr)
    assert type(actual) is int and actual == expected, (bounds, expr, actual, expected)


def series_checks():
    x = ("var", 0)
    y = ("var", 1)
    z = ("var", 2)
    for p in range(10):
        den, row = _series(p)
        assert len(row) == p + 2 and row[0] == 0
        # This difference has degree at most p, so p+1 points suffice.
        for n in range(p + 1):
            diff = sum(c * ((n + 1)**j - n**j) for j, c in enumerate(row))
            assert diff == den * n**p
        for n in (0, 1, 2, 11):
            check(((n,),), power(x, p))
        if p <= 8:
            for offset in (0, 1, 2, 7):
                for slope in (1, 3, 8):
                    check(((3,), (offset, slope)), ("-", power(y, p), ("*", 2, x)))
        if p <= 7:
            for offset in (0, 1, 2, 4):
                check(((3,), (1, 1), (offset, 2, 3)), ("+", power(z, p), 17))

    # Exercise all six coefficients of the terminal quadratic calculation.
    quadratic = ("+", ("*", ("-", x, 3), ("+", y, 5)),
                 ("-", ("*", 2, ("*", x, x)), ("*", y, y)))
    for n in (1, 2, 7):
        for offset, slope in ((0, 0), (0, 1), (2, 0), (1, 1), (7, 8)):
            check(((n,), (offset, slope)), quadratic)


def image_count(stop, degree):
    # Count functions into j labels by image size. Inclusion-exclusion
    # counts the onto maps, and summing C(j,k) gives C(stop,k+1).
    total = 0
    for k in range(degree + 1):
        onto = sum((-1)**(k - i) * comb(k, i) * i**degree for i in range(k + 1))
        total += comb(stop, k + 1) * onto
    return total


def random_expr(rng, d, degree, height):
    if not height or rng.randrange(6) == 0:
        if not degree or rng.randrange(3) == 0:
            return rng.randint(-6, 6)
        return ("var", rng.randrange(d))
    op = rng.choice(("+", "-", "*", "*"))
    if op == "*":
        left = rng.randrange(degree + 1)
        right = degree - left
    else:
        left = right = degree
    a = random_expr(rng, d, left, height - 1)
    b = a if left == right and rng.randrange(5) == 0 else random_expr(rng, d, right, height - 1)
    return op, a, b


def random_checks():
    rng = Random(364103)
    checked = 0
    for d in range(1, 6):
        for case in range(104):
            if case < 20:
                expr = power(("+", ("var", d - 1), rng.randint(-3, 3)), 10 - d)
            else:
                expr = random_expr(rng, d, 10 - d, 5)
            for _ in range(50):
                rows = [(rng.randint(0 if case < 8 else 1, 5),)]
                for i in range(1, d):
                    constant = rng.randint(0 if case < 30 else 1, 3)
                    slopes = tuple(rng.choice((0, 0, 0, 1, 1, 2)) for _ in range(i))
                    rows.append((constant, *slopes))
                try:
                    check(tuple(rows), expr)
                except TooLarge:
                    continue
                checked += 1
                break
            else:
                raise AssertionError("No small loop nest found")
    return checked


def exact_cases():
    n = 10**15
    x, y, z, w, v = (("var", i) for i in range(5))
    # A telescoping difference and the sum of triangular row counts.
    check(((n,),), ("-", power(("+", x, 1), 9), power(x, 9)), n**9)
    check(((n,), (1, 1)), ("-", x, y), comb(n + 1, 3))

    # Five decreasing positions, then an ordered choice of five smaller ones.
    decreasing = ((n,), (0, 1), (0, 0, 1), (0, 0, 0, 1), (0, 0, 0, 0, 1))
    falling = v
    for k in range(1, 5):
        falling = ("*", falling, ("-", v, k))
    check(decreasing, falling, 120 * comb(n, 10))
    check(decreasing, 1, comb(n, 5))
    box = tuple((n,) + (0,) * i for i in range(5))
    check(box, -7, -7*n**5)
    # Unused loops can carry a factor even through later symbolic divisions.
    check(((n,), (1, 1), (0, 0, 8), (n, 0, 0, 0)), 1, 8*n*comb(n + 1, 3))

    # The first m odd numbers sum to m squared, here m = n + 8*x + 3*y.
    first = n * (n - 1) // 2
    second = n * (n - 1) * (2*n - 1) // 6
    target = n**4 + 22*n*n*first + 73*n*second + 48*first*first
    check(((n,), (n, 0), (n, 8, 3)), ("+", ("*", 2, z), 1), target)

    # A telescoping inner sum leaves each seventh power in [n, 9*n) once.
    seventh = ("-", power(("+", z, 1), 7), power(z, 7))
    check(((n,), (8, 0), (n, 8, 1)), seventh, image_count(9*n, 7) - image_count(n, 7))
    # For positive y there are n+1-y rows containing y.
    check(((n,), (2, 1)), power(y, 8),
          (n + 1) * image_count(n + 1, 8) - image_count(n + 1, 9))

    rectangle = ((n,), (n - 1, 0), (n - 2, 0, 0))
    check(rectangle, ("*", ("-", y, x), ("+", z, 1)), -comb(n, 2)*comb(n - 1, 2))
    check(((n,), (n, 1), (0, 0, 0), (5, 2, 2, 2)), ("*", x, w), 0)
    check(((1,), (1, 2), (0, 3, 7), (n, 8, 0, 5)), -19, 0)

    # The same nontrivial subtree appears in both factors and opposite terms.
    a = ("+", ("*", x, y), ("-", z, 7))
    b = ("-", ("*", 3, w), v)
    check(decreasing, ("-", ("*", a, b), ("*", b, a)), 0)
    check(((3,), (2, 1), (1, 0, 1)), ("*", a, a))
    check(((1,), (1, 8), (1, 7, 8)), ("-", 0, power(a, 3)), 343)


if __name__ == "__main__":
    series_checks()
    count = random_checks()
    exact_cases()
    print(f"Passed {count} random nests, power-sum identities, edge cases and closed forms.")
