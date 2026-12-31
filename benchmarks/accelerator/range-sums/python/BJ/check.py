"""Independent point enumeration for small nests and exact identities at scale."""

import sys
from math import comb, factorial
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def var(i):
    return ("var", i)


def power(x, exponent):
    if not exponent:
        return 1
    product = x
    for _ in range(1, exponent):
        product = ("*", product, x)
    return product


def validate(bounds, expr):
    assert type(bounds) is tuple and 1 <= len(bounds) <= 5
    for i, row in enumerate(bounds):
        assert type(row) is tuple and len(row) == i + 1
        assert all(type(v) is int for v in row)
        assert 0 <= row[0] <= 10**15 and all(0 <= v <= 8 for v in row[1:])

    def dimensions(e):
        if type(e) is int:
            assert abs(e) <= 1_000_000
            return 1, 1, 0
        assert type(e) is tuple
        if e[0] == "var":
            assert len(e) == 2 and type(e[1]) is int and 0 <= e[1] < len(bounds)
            return 1, 1, 1
        op, a, b = e
        assert op in ("+", "-", "*")
        na, da, pa = dimensions(a)
        nb, db, pb = dimensions(b)
        return na + nb + 1, max(da, db) + 1, pa + pb if op == "*" else max(pa, pb)

    size, depth, degree = dimensions(expr)
    assert size <= 63 and depth <= 24 and degree + len(bounds) <= 10


def exhaustive(bounds, expr):
    remaining = 2048

    def value(node, point):
        if type(node) is int:
            return node
        if node[0] == "var":
            return point[node[1]]
        op, a, b = node
        x, y = value(a, point), value(b, point)
        if op == "+":
            return x + y
        if op == "-":
            return x - y
        return x * y

    def visit(prefix):
        nonlocal remaining
        if len(prefix) == len(bounds):
            return value(expr, prefix)
        row = bounds[len(prefix)]
        stop = row[0]
        for k, x in enumerate(prefix):
            stop += row[k + 1] * x
        remaining -= stop
        if remaining < 0:
            raise AssertionError("tiny oracle budget exceeded")
        return sum(visit(prefix + (x,)) for x in range(stop))

    return visit(())


def verify(bounds, expr, expected=None):
    validate(bounds, expr)
    if expected is None:
        expected = exhaustive(bounds, expr)
    answer = solve(bounds, expr)
    assert type(answer) is int and answer == expected, (bounds, expr, expected, answer)


def random_job(seed):
    rng = Random(seed)
    d = 1 + seed % 5
    bounds = []
    maxima = []
    cap = 1
    for i in range(d):
        if seed % 11 == 0:
            row = (rng.randrange(1, 4),) + (0,) * i
        elif i == 0:
            row = (0 if seed % 19 == 0 else rng.randrange(1, 6),)
        elif seed % 3 == 0:
            dep = rng.randrange(i)
            row = (rng.randrange(3),) + tuple(int(k == dep) for k in range(i))
        else:
            row = (rng.randrange(4),) + tuple(rng.choice((0, 0, 1, 1, 2, 3, 8)) for _ in range(i))
        stop = row[0] + sum(v * h for v, h in zip(row[1:], maxima))
        if cap * stop > 300:
            stop = min(2, 300 // cap)
            row = (stop,) + (0,) * i
        maxima.append(max(0, stop - 1))
        cap *= max(1, stop)
        bounds.append(row)

    def tree(level, degree):
        if level == 0 or rng.randrange(6) == 0:
            if degree and rng.randrange(4):
                return var(rng.randrange(d))
            return rng.choice((-1_000_000, -5, -1, 0, 1, 2, 17, 1_000_000))
        op = rng.choice(("+", "-", "*", "*"))
        if op == "*":
            split = rng.randrange(degree + 1)
            return op, tree(level - 1, split), tree(level - 1, degree - split)
        return op, tree(level - 1, degree), tree(level - 1, degree)

    limit = 10 - d
    x, y = var(rng.randrange(d)), var(d - 1)
    style = seed % 13
    if style == 0:
        expr = power(y, limit)
    elif style == 1:
        expr = ("-", ("*", x, y), ("*", y, x))
    elif style == 2:
        expr = ("-", -13, ("*", x, ("-", y, 8)))
    elif style == 3:
        expr = tree(4, limit // 2)
        expr = ("*", expr, expr)
    elif style == 4:
        expr = 0
    elif style == 5:
        expr = ("-", tree(4, limit), power(x, limit))
    else:
        expr = tree(5, limit)
    return tuple(bounds), expr


def edges():
    for p in range(10):
        for n in range(13):
            verify(((n,),), power(var(0), p))
    for p in range(9):
        expr = ("*", power(var(0), 8 - p), power(var(1), p))
        for offset, slope in ((0, 1), (1, 1), (2, 1), (0, 8), (1, 3), (2, 8), (5, 2), (6, 0)):
            for n in (1, 2, 4, 7, 11):
                verify(((n,), (offset, slope)), expr)
    verify(((1,), (1, 8), (2, 5, 8), (2, 2, 0, 1)), ("-", var(3), var(1)))
    verify(((5,), (1, 0), (0, 0, 8)), -17)
    verify(((2,), (2, 1), (0, 2, 3)), power(("-", var(2), var(0)), 7))
    verify(((1,), (0, 1), (9, 1, 1)), ("+", -3, var(2)))
    # All 252 monomial keys through degree five occur in this expansion.
    dense = 1
    for i in range(5):
        dense = ("+" if i % 2 else "-", dense, var(i))
    bounds = ((2,), (1, 1), (1, 1, 1), (0, 1, 1, 1), (1, 1, 1, 1, 1))
    verify(bounds, power(dense, 5))


def large():
    n = 10**15
    # Telescope (x+1)^(p+1) - x^(p+1) to get moments independently.
    sums = []
    for p in range(10):
        lower = sum(comb(p + 1, j) * sums[j] for j in range(p))
        sums.append((n ** (p + 1) - lower) // (p + 1))
    verify(((n,),), power(var(0), 9), sums[9])
    triangle = ((n,), (0, 1))
    verify(triangle, power(("-", var(0), var(1)), 2), n * n * (n * n - 1) // 12)
    verify(triangle, power(var(1), 8), (n - 1) * sums[8] - sums[9])

    strict = ((n,), (0, 1), (0, 0, 1), (0, 0, 0, 1), (0, 0, 0, 0, 1))
    verify(strict, 1, comb(n, 5))
    weak = ((n,), (1, 1), (1, 0, 1), (1, 0, 0, 1), (1, 0, 0, 0, 1))
    falling = var(4)
    for j in range(1, 5):
        falling = ("*", falling, ("-", var(4), j))
    verify(weak, falling, factorial(5) * comb(n + 4, 10))

    # The negative sum of the first L odd numbers is -L^2.
    bounds = ((n,), (n, 0), (n, 3, 8))
    magnitude = n**4 + 22 * n**2 * sums[1] + 73 * n * sums[2] + 48 * sums[1]**2
    verify(bounds, ("-", -1, ("*", 2, var(2))), -magnitude)
    independent = tuple((n,) + (0,) * i for i in range(5))
    product = ("*", power(var(2), 2), power(var(4), 3))
    verify(independent, product, n**3 * sums[2] * sums[3])
    verify(((n,), (1, 0), (0, 0, 8)), 19, 0)

    # Summing consecutive eighth-power differences leaves the eighth
    # power of the affine stop. Expand only that known endpoint here.
    diff = ("-", power(("+", var(1), 1), 8), power(var(1), 8))
    known = sum(comb(8, k) * n ** (8 - k) * 8**k * sums[k] for k in range(9))
    verify(((n,), (n, 8)), diff, known)


if __name__ == "__main__":
    for seed in range(640):
        verify(*random_job(seed))
    edges()
    large()
    print("640 random jobs, 495 small boundaries and nine large identities passed")
