"""Differential, algebraic and large closed-form checks for the loop sum."""

from math import comb, factorial, prod
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import _powers, solve


def value(expr, positions):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return positions[expr[1]]
    op, a, b = expr
    x, y = value(a, positions), value(b, positions)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    return x * y


def shape(expr):
    if type(expr) is int:
        return 1, 1, 0
    if expr[0] == "var":
        return 1, 1, 1
    op, a, b = expr
    n, d, t = shape(a)
    m, e, u = shape(b)
    return 1 + n + m, 1 + max(d, e), t + u if op == "*" else max(t, u)


def work_bound(bounds):
    # Include partial prefixes to cap work even when a later range is empty.
    maxima = []
    total, width = 0, 1
    for row in bounds:
        stop = row[0] + sum(a * x for a, x in zip(row[1:], maxima))
        if stop == 0:
            break
        maxima.append(stop - 1)
        width *= stop
        total += width
    return total


def direct(bounds, expr):
    assert work_bound(bounds) <= 1500
    current = [0] * len(bounds)

    def visit(i):
        if i == len(bounds):
            return value(expr, current)
        bound = bounds[i]
        end = bound[0]
        for k in range(i):
            end += bound[k + 1] * current[k]
        result = 0
        for pos in range(end):
            current[i] = pos
            result += visit(i + 1)
        return result

    return visit(0)


def verify(bounds, expr, expected=None):
    nodes, depth, degree = shape(expr)
    assert nodes <= 63 and depth <= 24 and degree + len(bounds) <= 10
    if expected is None:
        expected = direct(bounds, expr)
    got = solve(bounds, expr)
    assert type(got) is int and got == expected, (bounds, expr, expected, got)


def coefficient_checks():
    # By the binomial theorem, check every coefficient of F(x+1)-F(x).
    for r in range(10):
        terms = _powers(r)
        assert all(1 <= power <= r + 1 for power, c in terms)
        for k in range(r + 1):
            difference = sum(c * comb(power, k) for power, c in terms if power > k)
            assert difference == (2520 if k == r else 0)


def random_checks():
    rng = Random(823063)
    for trial in range(600):
        dimensions = 1 + trial % 5

        def random_expr(height, budget):
            if not height or rng.randrange(5) == 0:
                if not budget or rng.randrange(4) == 0:
                    return rng.choice((-1_000_000, -7, -1, 0, 1, 3, 1_000_000))
                return "var", rng.randrange(dimensions)
            op = rng.choice(("+", "-", "*", "*"))
            if op == "*":
                split = rng.randrange(budget + 1)
                return op, random_expr(height - 1, split), random_expr(height - 1, budget - split)
            left = random_expr(height - 1, budget)
            return op, left, (left if rng.randrange(6) == 0 else random_expr(height - 1, budget))

        for _ in range(40):
            rows = []
            for i in range(dimensions):
                c = rng.choice((0, 1, 1, 2, 3, 4))
                if trial % 7 == 0:
                    row = (c,) + (0,) * i
                elif i and trial % 3 == 0:
                    row = (c,) + (0,) * (i - 1) + (1,)
                else:
                    row = (c,) + tuple(rng.choice((0, 0, 0, 1, 1, 2, 3, 8)) for _ in range(i))
                rows.append(row)
            bounds = tuple(rows)
            if work_bound(bounds) <= 400:
                break
        else:
            raise AssertionError("Could not construct a bounded example")
        expr = random_expr(5, 10 - dimensions)
        verify(bounds, expr)


def falling(x, degree):
    term = x
    for k in range(1, degree):
        term = "*", term, ("-", x, k)
    return term


def boundaries():
    x, y, z, w, h = (("var", i) for i in range(5))
    for n in (0, 1, 2, 7):
        for op in ("+", "-", "*"):
            for left in (x, -2, 0, 4):
                for right in (x, -3, 0, 5):
                    verify(((n,),), (op, left, right))
        for c in (0, 1, 2, 5):
            for a in (0, 1, 2, 8):
                bounds = ((n,), (c, a))
                for expr in (-4, 0, x, y, ("*", y, y), ("-", x, x), ("*", x, y),
                             ("*", ("+", x, ("*", 3, y)), ("-", y, 2)), ("*", x, x)):
                    verify(bounds, expr)
    dense = ((2,), (1, 1), (0, 1, 1), (2, 1, 0, 1), (1, 1, 0, 1, 1))
    base = ("+", ("+", x, y), ("+", ("-", z, w), h))
    term = base
    for _ in range(4):
        term = "*", term, base
    verify(dense, term)
    verify(dense, ("-", ("*", base, z), ("*", z, base)))
    rows = ((4,), (0, 1), (1, 1, 1), (2, 0, 0, 1))
    verify(rows, ("*", falling(w, 4), ("-", x, ("*", y, z))))
    deep = x
    for _ in range(23):
        deep = ("-", 1, deep)
    verify(((6,),), deep)
    layer = [x, y, -1, -2] * 8
    while len(layer) > 1:
        layer = [("+", a, b) for a, b in zip(layer[::2], layer[1::2])]
    verify(((5,), (2, 1)), layer[0])


def large_checks():
    n = 10**15
    x, y, z, w, h = (("var", i) for i in range(5))
    # Choosing the maximum first counts each subset exactly once.
    for r in range(1, 10):
        verify(((n,),), falling(x, r), factorial(r) * comb(n, r + 1))
    verify(((2,), (n, 8)), falling(y, 8), factorial(8) * (comb(n, 9) + comb(n + 8, 9)))
    verify(((n,), (1, 1)), falling(y, 8), factorial(8) * comb(n + 1, 10))
    descending = ((n,), (0, 1), (0, 0, 1), (0, 0, 0, 1), (0, 0, 0, 0, 1))
    verify(descending, 1, comb(n, 5))
    verify(descending, falling(h, 5), 120 * comb(n, 10))
    # The four nonnegative gaps of three weakly ordered positions are symmetric.
    verify(((n,), (1, 1), (1, 0, 1)), ("-", x, y), comb(n + 2, 4))
    widths = (n, n - 7, n - 20, n - 100, n - 91)
    rectangle = tuple((a,) + (0,) * i for i, a in enumerate(widths))
    verify(rectangle, ("*", ("*", x, y), ("*", z, ("*", w, h))),
           prod(a * (a - 1) // 2 for a in widths))
    # Summing z up to H = c + 3*x + 8*y gives H*(H-1)/2.
    m, c = n - 51, n - 109
    tx, ty = comb(n, 2), comb(m, 2)
    sx, sy = tx * (2 * n - 1) // 3, ty * (2 * m - 1) // 3
    twice = (n * m * c * (c - 1) + (2 * c - 1) * (3 * m * tx + 8 * n * ty)
             + 9 * m * sx + 64 * n * sy + 48 * tx * ty)
    verify(((n,), (m, 0), (c, 3, 8)), z, twice // 2)
    verify(((n,), (1, 0), (0, 0, 8), (n, 8, 8, 8)), -77, 0)


if __name__ == "__main__":
    coefficient_checks()
    random_checks()
    boundaries()
    large_checks()
    print("Passed polynomial identities, 600 random examples, boundary checks and 17 huge sums")
