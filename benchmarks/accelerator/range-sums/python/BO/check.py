"""Independent literal loop checks, power identities and large exact examples."""

from math import comb, factorial
from operator import add, mul, sub
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import _PLUS_TWO, _POWER, solve


OPS = {"+": add, "-": sub, "*": mul}


def var(i):
    return "var", i


def product(items):
    it = iter(items)
    value = next(it)
    for item in it:
        value = ("*", value, item)
    return value


def falling(x, count):
    return product(("-", x, k) for k in range(count))


def evaluate(expr, indices):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return indices[expr[1]]
    op, a, b = expr
    return OPS[op](evaluate(a, indices), evaluate(b, indices))


def literal(bounds, expr):
    # Charge partial prefixes even if all their inner ranges are empty.
    budget = 2560

    def visit(indices):
        nonlocal budget
        if len(indices) == len(bounds):
            return evaluate(expr, indices)
        row = bounds[len(indices)]
        stop = row[0] + sum(c*x for c, x in zip(row[1:], indices))
        assert 0 <= stop <= budget
        budget -= stop
        return sum(visit(indices + (x,)) for x in range(stop))

    return visit(())


def verify(bounds, expr, expected=None):
    if expected is None:
        expected = literal(bounds, expr)
    actual = solve(bounds, expr)
    assert type(actual) is int and actual == expected, (bounds, expr, actual, expected)


def check_powers():
    # P(0)=0 and P(x+1)-P(x)=2520*x**r uniquely determine every table row.
    assert len(_POWER) == len(_PLUS_TWO) == 9
    for r, row in enumerate(_POWER):
        assert all(1 <= k <= r + 1 for k, _ in row)
        shifted = _PLUS_TWO[r]
        assert len(shifted) == r + 2 and shifted[0] == (5040 if r == 0 else 2520)
        for j in range(r + 1):
            change = sum(a * comb(k, j) for k, a in row if k > j)
            assert change == (2520 if j == r else 0)
            change = sum(a * comb(k, j) for k, a in enumerate(shifted) if k > j)
            assert change == 2520 * comb(r, j) * 2**(r - j)
    for r in range(10):
        single = product([var(0)] * r) if r else 1
        for n in range(17):
            verify(((n,),), single)
        if r < 9:
            inner = product([var(1)] * r) if r else 1
            for offset in range(7):
                for rate in range(9):
                    verify(((6,), (offset, rate)), inner)
    # Telescoping (i+1)**k - i**k checks the numeric formulas jointly.
    for n in (61, 10**15 - 1):
        moments = [solve(((n,),), 1)]
        for r in range(1, 10):
            moments.append(solve(((n,),), product([var(0)] * r)))
            assert sum(comb(r + 1, j) * s for j, s in enumerate(moments)) == n**(r + 1)


def random_query(rng, job):
    d = rng.randint(1, 5)
    shape = job % 7
    rows = []
    maxima = []
    paths = 1
    for i in range(d):
        weights = [0] * i
        c = rng.randint(1, 4)
        if not i:
            if shape == 6:
                c = rng.randrange(3)
        elif shape == 1:
            weights[i - 1] = 1
            c = rng.randrange(3)
        elif shape == 2:
            weights[rng.randrange(i)] = rng.randrange(1, 9)
            c = rng.randrange(4)
        elif shape == 3:
            weights = [rng.randrange(3) for _ in range(i)]
            c = rng.randrange(3)
        elif shape == 4:
            weights = [rng.randrange(9) for _ in range(i)]
        elif shape == 5:
            c = rng.randrange(3)
            if i == d - 1:
                c = 0
        elif shape == 6:
            weights[rng.randrange(i)] = 1
            c = rng.randrange(2)
        high = c + sum(a*b for a, b in zip(maxima, weights))
        if paths * high > 512:
            weights, c, high = [0] * i, 1, 1
        rows.append((c, *weights))
        maxima.append(max(0, high - 1))
        paths *= high

    def draw(level, budget):
        if not level or rng.randrange(5) == 0:
            if budget and rng.randrange(4):
                return var(rng.randrange(d))
            return rng.choice((-1_000_000, -7, -1, 0, 1, 3, 1_000_000))
        sign = rng.choice(("+", "-", "*", "*"))
        if sign == "*":
            left = rng.randrange(budget + 1)
            return sign, draw(level - 1, left), draw(level - 1, budget - left)
        return sign, draw(level - 1, budget), draw(level - 1, budget)

    degree = 10 - d
    x = var(rng.randrange(d))
    kind = (job // 7) % 9
    if kind == 0:
        expr = product([x] * degree)
    elif kind == 1:
        a = draw(3, degree - 1)
        expr = ("-", ("*", x, a), ("*", a, x))
    elif kind == 2:
        expr = ("-", draw(4, degree), 100)
    elif kind == 3:
        expr = rng.choice((0, 1, -321))
    elif kind == 4:
        expr = ("*", ("-", x, 2), ("+", draw(3, degree - 1), x))
    else:
        expr = draw(4, degree)
    return tuple(rows), expr


def edges():
    # Position 1 is always zero when present, but it admits only i=1.
    b = ((2,), (0, 1), (1, 1, 8))
    verify(b, ("-", var(0), 9), -16)
    verify(b, ("+", var(1), 5), 10)
    verify(((1,), (0, 8), (2, 1, 0)), 9, 0)
    verify(((0,),), 1, 0)
    verify(((2,), (2, 0)), ("-", var(0), var(1)), 0)

    # A sign and a position must distribute to a whole product exactly once.
    x, y, z = map(var, range(3))
    a, b = ("+", x, 3), ("-", y, z)
    left = ("*", -7, ("*", z, ("*", a, b)))
    right = ("*", ("*", b, a), ("*", z, -7))
    expression = ("-", left, ("-", right, 5))
    mixed = ((5,), (2, 1), (2, 1, 1))
    verify(mixed, expression, 5 * literal(mixed, 1))
    verify(mixed, ("-", left, right), 0)
    verify(mixed, ("+", left, right))
    verify(mixed, ("*", left, 0), 0)

    # Five repetitions of a five-variable sum create 126 monomials.
    term = var(0)
    for j in range(1, 5):
        term = ("+", term, var(j))
    bounds = ((3,), (2, 0), (1, 1, 1), (2, 0, 1, 0), (1, 1, 0, 0, 1))
    verify(bounds, product([term] * 5))
    nodes = [var(i % 5) for i in range(32)]
    while len(nodes) > 1:
        nodes = [("+", a, b) for a, b in zip(nodes[::2], nodes[1::2])]
    verify(bounds, nodes[0])
    deep = var(4)
    for _ in range(23):
        deep = ("-", 3, deep)
    verify(bounds, deep)


def large():
    n = 10**15
    verify(((n,),), falling(var(0), 9), factorial(9) * comb(n, 10))
    # Choose five positions below the last member of a strict five-chain.
    strict = ((n,), (0, 1), (0, 0, 1), (0, 0, 0, 1), (0, 0, 0, 0, 1))
    verify(strict, falling(var(4), 5), factorial(5) * comb(n, 10))
    weak = ((n,), (1, 1), (1, 0, 1), (1, 0, 0, 1))
    verify(weak, -37, -37 * comb(n + 3, 4))
    # Sum choose(k,7) first over k<j, then j<i+2, then i<n.
    verify(((n,), (2, 1), (0, 0, 1)), falling(var(2), 7),
           factorial(7) * comb(n + 2, 10))
    cube = tuple((n,) + (0,) * i for i in range(5))
    verify(cube, product([-8] + [var(i) for i in range(5)]), -8 * comb(n, 2)**5)
    verify(cube[:-1] + ((0, 0, 0, 0, 0),), 1_000_000, 0)

    # Expand twice the triangular number of c+8i+7j over a rectangle.
    m, c = n - 19, n - 3
    x, y = comb(n, 2), comb(m, 2)
    xx, yy = 2 * comb(n, 3) + x, 2 * comb(m, 3) + y
    twice = c*(c - 1)*n*m + (2*c - 1)*(8*x*m + 7*y*n)
    twice += 64*xx*m + 112*x*y + 49*yy*n
    verify(((n,), (m, 0), (c, 8, 7)), var(2), twice // 2)


if __name__ == "__main__":
    check_powers()
    rng = Random(518019)
    for job in range(630):
        verify(*random_query(rng, job))
    edges()
    large()
    print("Passed 630 random cases, all power identities, edge cases and seven large examples.")
