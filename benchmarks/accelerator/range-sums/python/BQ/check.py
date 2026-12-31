"""Bounded literal comparison, polynomial identities and large exact sums."""

from math import comb
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import _moments, _rows, solve


class TooManyPoints(Exception):
    pass


def literal(bounds, expr):
    # Charge every nonempty prefix, even if the next loop is empty.
    budget = 384
    position = [0] * len(bounds)

    def value(node):
        if type(node) is int:
            return node
        if node[0] == "var":
            return position[node[1]]
        op, a, b = node
        if op == "+":
            return value(a) + value(b)
        if op == "-":
            return value(a) - value(b)
        return value(a) * value(b)

    def visit(i):
        nonlocal budget
        if i == len(bounds):
            return value(expr)
        row = bounds[i]
        stop = row[0]
        for j in range(i):
            stop += row[j + 1] * position[j]
        budget -= stop
        if budget < 0:
            raise TooManyPoints
        total = 0
        for x in range(stop):
            position[i] = x
            total += visit(i + 1)
        return total

    return visit(0)


def verify(bounds, expr, expected):
    actual = solve(bounds, expr)
    assert type(actual) is int and actual == expected, (bounds, expr, actual, expected)


def sample(bounds, expr):
    verify(bounds, expr, literal(bounds, expr))


def power(x, p):
    if p == 0:
        return 1
    result = x
    for _ in range(p - 1):
        result = ("*", result, x)
    return result


def coefficients():
    # Agreement at p+2 points determines a polynomial of degree <= p+1.
    for offset in range(3):
        rows = _rows(offset)
        assert len(rows) == 9
        for p, row in enumerate(rows):
            assert max(e for e, _ in row) == p + 1
            for x in range(p + 2):
                got = sum(c * x**e for e, c in row)
                assert got == 2520 * sum(i**p for i in range(x + offset))
    for n in range(24):
        for p in range(10):
            expected = sum(i**p for i in range(n))
            assert _moments(n, p)[p] == expected
            sample(((n,),), power(("var", 0), p))
    n = 10**15
    big, prev = _moments(n, 9), _moments(n - 1, 9)
    for p in range(10):
        assert big[p] - prev[p] == (n - 1)**p


def random_expr(rng, d, degree, height):
    if not height or rng.randrange(5) == 0:
        if degree and rng.randrange(4):
            return ("var", rng.randrange(d))
        return rng.choice((-1_000_000, -7, -1, 0, 1, 2, 5, 1_000_000))
    op = rng.choice(("+", "-", "*", "*"))
    a = b = degree
    if op == "*":
        a = rng.randrange(degree + 1)
        b = degree - a
    return (op, random_expr(rng, d, a, height - 1),
            random_expr(rng, d, b, height - 1))


def random_cases():
    rng = Random(57821)
    checked = 0
    for index in range(750):
        d = rng.randint(1, 5)
        mode = index % 5
        rows = [(rng.randrange(5),)]
        for i in range(1, d):
            if mode == 0:
                row = (rng.randrange(4),) + (0,) * i
            elif mode in (1, 2):
                parent = rng.randrange(i)
                row = (rng.randrange(3),) + tuple(int(j == parent) for j in range(i))
            elif mode == 3:
                row = (rng.randrange(3),) + tuple(rng.randrange(3) for _ in range(i))
            else:
                row = (rng.randrange(6),) + tuple(rng.choice((0, 0, 1, 3, 8)) for _ in range(i))
            rows.append(row)
        bounds = tuple(rows)
        expr = random_expr(rng, d, 10 - d, 4 if index % 7 == 0 else 5)
        if index % 7 == 0:
            expr = ("-", expr, expr)
        try:
            expected = literal(bounds, expr)
        except TooManyPoints:
            continue
        verify(bounds, expr, expected)
        checked += 1
    assert checked >= 360
    return checked


def targeted():
    x, y, z = (("var", i) for i in range(3))
    for offset in range(3):
        for a in range(9):
            for b in range(9 - a):
                sample(((6,), (offset, 1)), ("*", power(x, a), power(y, b)))
    sample(((0,), (8, 8)), y)
    sample(((4,), (0, 0)), -13)
    sample(((4,), (0, 1)), ("-", y, x))
    sample(((5,), (3, 8)), power(("-", y, x), 8))
    sample(((3,), (1, 1), (2, 4, 8)), power(("+", z, ("-", y, x)), 7))
    sample(((3,), (2, 0), (2, 1, 0), (1, 0, 1, 0)), ("*", z, ("var", 3)))
    sample(((3,), (2, 0), (2, 0, 0), (3, 0, 0, 0), (1, 0, 0, 0, 1)),
           ("*", ("-", x, y), ("+", ("var", 4), z)))
    sample(((4,), (2, 1), (0, 1, 1)), ("-", ("*", x, y), ("*", y, x)))
    sample(((4,), (1, 0), (0, 0, 8)), 6)
    sample(((5,), (2, 1)), ("*", ("-", x, x), ("+", y, 1)))
    unit = ((1,), (1, 8), (1, 1, 5), (1, 1, 2, 3), (1, 8, 7, 6, 5))
    dense = -3
    for i in range(5):
        dense = ("+", dense, ("var", i))
    dense = power(dense, 5)
    sample(unit, dense)
    sample(unit[:-1] + ((0, 8, 7, 6, 5),), dense)
    sample(((2,), (1, 1), (1, 1, 1), (1, 1, 1, 1), (1, 1, 1, 1, 1)), dense)
    sample(((2,), (3, 0), (2, 0, 0), (2, 0, 0, 0), (2, 0, 0, 0, 0)), dense)
    sample(((7,), (3, 8)), -999999)
    sample(((7,), (0, 2)), ("*", ("-", 0, y), ("+", 2, y)))
    sample(((4,), (1, 0), (2, 1, 0)), ("*", ("+", 4, ("-", x, x)), ("-", z, 2)))
    chain = x
    for _ in range(23):
        chain = ("*", chain, -1_000_000)
    sample(((4,),), chain)


def huge():
    n = 10**15
    x, y, z, _, w = (("var", i) for i in range(5))
    # Telescoping successive ninth powers.
    verify(((n,),), ("-", power(("+", x, 1), 9), power(x, 9)), n**9)
    verify(((n,), (2, 1)), y, comb(n + 2, 3))
    # Five ordered choices followed by five distinct ordered labels
    # drawn from below the smallest choice.
    falling = w
    for j in range(1, 5):
        falling = ("*", falling, ("-", w, j))
    strict = ((n,), (0, 1), (0, 0, 1), (0, 0, 0, 1), (0, 0, 0, 0, 1))
    verify(strict, falling, 120 * comb(n, 10))
    weak = ((n,),) + tuple((1,) + row[1:] for row in strict[1:])
    verify(weak, -123, -123 * comb(n + 4, 5))
    square = ((n,), (n, 0), (n, 0, 0), (n, 0, 0, 0))
    verify(square, power(("-", x, y), 2), n**4 * (n * n - 1) // 6)
    # Odd numbers across the innermost loop sum to the square of its stop.
    a, b, c = n - 1, n - 9, n - 19
    ax, by = comb(a, 2), comb(b, 2)
    ax2 = a * (a - 1) * (2 * a - 1) // 6
    by2 = b * (b - 1) * (2 * b - 1) // 6
    expected = (a * b * c**2 + 9 * b * ax2 + 64 * a * by2
                + 6 * b * c * ax + 16 * a * c * by + 48 * ax * by)
    verify(((a,), (b, 0), (c, 3, 8)), ("+", ("*", 2, z), 1), expected)
    verify(((n,), (1, 0), (0, 0, 8)), x, 0)
    # A dense expansion on four outer axes with sixteen separate stops.
    mixed = ((2,), (2, 0), (2, 0, 0), (2, 0, 0, 0), (n, 8, 7, 6, 5))
    expected = sum((n + 8*i + 7*j + 6*k + 5*l)**5
                   for i in range(2) for j in range(2)
                   for k in range(2) for l in range(2))
    verify(mixed, ("-", power(("+", w, 1), 5), power(w, 5)), expected)


if __name__ == "__main__":
    coefficients()
    targeted()
    count = random_cases()
    huge()
    print("Random literal cases", count)
    print("Coefficient, boundary and eight large checks passed")
