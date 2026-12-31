"""Bounded enumeration, algebraic coefficient checks and large identities."""

import sys
from math import comb
from operator import add, mul, sub
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import _moments, _rows, solve


OPS = {"+": add, "-": sub, "*": mul}


def var(i):
    return "var", i


def fold(op, items):
    if len(items) == 1:
        return items[0]
    m = len(items) // 2
    return op, fold(op, items[:m]), fold(op, items[m:])


def shape(expr):
    if type(expr) is int:
        return 0, 1, 1
    if expr[0] == "var":
        return 1, 1, 1
    op, a, b = expr
    l, m, n = shape(a)
    r, s, t = shape(b)
    return (l + r if op == "*" else max(l, r)), 1 + max(m, s), 1 + n + t


def value(expr, prefix):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return prefix[expr[1]]
    op, a, b = expr
    return OPS[op](value(a, prefix), value(b, prefix))


def oracle(bounds, expr):
    visits = 0

    def walk(prefix):
        nonlocal visits
        visits += 1
        if visits > 4096:
            raise ValueError("tiny oracle work limit exceeded")
        if len(prefix) == len(bounds):
            return value(expr, prefix)
        row = bounds[len(prefix)]
        n = row[0]
        for i, v in enumerate(prefix):
            n += v * row[i + 1]
        total = 0
        for j in range(n):
            total += walk(prefix + (j,))
        return total

    return walk(())


def verify(bounds, expr, expected=None):
    degree, depth, nodes = shape(expr)
    assert degree + len(bounds) <= 10 and depth <= 24 and nodes <= 63
    if expected is None:
        expected = oracle(bounds, expr)
    got = solve(bounds, expr)
    assert type(got) is int and got == expected, (bounds, expr, got, expected)
    return got


def extrapolate(values, n):
    # Newton interpolation for an integer-valued polynomial supplied at
    # consecutively spaced arguments starting at zero.
    out = 0
    for k in range(len(values)):
        out += comb(n, k) * values[0]
        values = [b - a for a, b in zip(values, values[1:])]
    return out


def power_sum(n, k):
    total = 0
    samples = [0]
    for j in range(k + 1):
        total += j**k
        samples.append(total)
    return extrapolate(samples, n)


def coefficients():
    # Term by term, verify F(0) = 0 and F(x+1) - F(x) = 2520 * x**k.
    assert len(_rows()) == 9
    for k, row in enumerate(_rows()):
        assert all(1 <= j <= k + 1 for j, _ in row)
        for i in range(k + 1):
            diff = sum(a * comb(j, i) for j, a in row if j > i)
            assert diff == (2520 if i == k else 0)
    for n in (*range(15), 10**15 - 1, 10**15):
        expected = tuple(power_sum(n, k) for k in range(10))
        for k in range(10):
            assert _moments(n, k) == expected[:k + 1]


def small(seed):
    rng = Random(seed)
    d = rng.randint(1, 5)
    family = seed % 8
    bounds, maxima = [], []
    volume = 1
    blank = rng.randrange(d)
    for i in range(d):
        base = rng.randint(1, 4)
        weights = [0] * i
        if family == 1 and i == blank:
            base = 0
        elif i and family in (2, 3, 4):
            weights[rng.randrange(i)] = 1
            base = family - 2
        elif i and family >= 5:
            base = rng.randrange(3)
            top = 8 if family == 7 else 2
            weights = [rng.randint(0, top) for _ in range(i)]
        limit = base + sum(a * x for a, x in zip(weights, maxima))
        if volume * limit > 512:
            base = limit = rng.randint(1, min(3, 512 // volume))
            weights = [0] * i
        maxima.append(max(0, limit - 1))
        volume *= limit
        bounds.append((base, *weights))

    def expression(budget, levels):
        if levels == 0 or rng.randrange(5) == 0:
            if not budget or rng.randrange(4) == 0:
                return rng.choice((-1_000_000, -17, -2, -1, 0, 1, 3, 1_000_000))
            return var(rng.randrange(d))
        op = rng.choice(("+", "-", "*", "*"))
        if op == "*":
            split = rng.randint(0, budget)
            return op, expression(split, levels - 1), expression(budget - split, levels - 1)
        return op, expression(budget, levels - 1), expression(budget, levels - 1)

    if seed % 11 == 0:
        expr = fold("*", [var(d - 1)] * (10 - d))
    elif seed % 17 == 0:
        part = expression(10 - d, 3)
        expr = ("-", part, part)
    else:
        expr = expression(rng.randint(1, 10 - d), 4)
    verify(tuple(bounds), expr)


def boundaries():
    dense = ((2,), (2, 1), (1, 1, 1), (0, 1, 1, 1), (0, 2, 0, 1, 1))
    pieces = [fold("+", [var(i) for i in range(5)] + [-2] * (1 + (k < 2)))
              for k in range(5)]
    full = fold("*", pieces)
    assert shape(full)[2] == 63
    verify(dense, full)
    skew = var(0)
    for i in range(23):
        skew = ("-", skew, var(i % 5))
    assert shape(skew)[1] == 24
    verify(dense, skew)
    verify(((2,), (0, 1), (0, 0, 8)), 1)
    verify(((1,), (0, 1), (5, 7, 4)), -7)
    verify(((3,), (1, 0), (1, 0, 8), (2, 1, 2, 3)), ("+", var(2), var(3)))
    verify(((4,), (1, 1), (0, 2, 1)), ("*", var(0), ("-", var(1), var(0))))
    for degree in range(9):
        term = fold("*", [var(1)] * degree) if degree else -5
        for stop in ((0, 1), (1, 1), (2, 1), (3, 1), (0, 8), (5, 7)):
            verify(((5,), stop), term)


def large():
    n = 10**15
    verify(((n,),), fold("*", [var(0)] * 9), power_sum(n, 9))
    verify(((1,), (0, 8), (n, 8, 8)), 12345, 0)
    verify(((n,), (n, 0), (n, 0, 0), (n, 0, 0, 0), (n, 0, 0, 0, 0)),
           -1_000_000, -1_000_000 * n**5)

    # Rearrange a triangular sum to count the number of rows containing y.
    eighth = fold("*", [var(1)] * 8)
    for c in (0, 1, 2):
        m = n + c - 1
        verify(((n,), (c, 1)), eighth, m * power_sum(m, 8) - power_sum(m, 9))

    # Five distinct descending indices. The falling factorial chooses five
    # extra, ordered distinct positions below the smallest of those indices.
    chain = ((n,), (0, 1), (0, 0, 1), (0, 0, 0, 1), (0, 0, 0, 0, 1))
    falling = fold("*", [("-", var(4), i) for i in range(5)])
    verify(chain, falling, 120 * comb(n, 10))

    # Count a three-dimensional region by its cross-sectional areas.
    a, b = n - 53, n // 3
    first = n * (n - 1) // 2
    second = n * (n - 1) * (2 * n - 1) // 6
    lengths = a * n + 8 * first
    weighted = a * first + 8 * second
    squared = n * a * a + 16 * a * first + 64 * second
    verify(((n,), (a, 8), (b, 6, 7)), 1,
           b * lengths + 6 * weighted + 7 * (squared - lengths) // 2)

    # Summing a seventh-degree expression three times raises its degree in
    # the outer stop to at most ten. Eleven tiny totals determine the answer.
    base = ("-", ("+", var(0), ("*", 2, var(1))), var(2))
    expr = ("*", fold("*", [base] * 5), ("+", 1, ("*", var(1), var(2))))
    inner = ((1, 1), (1, 1, 1))
    samples = [oracle(((i,),) + inner, expr) for i in range(11)]
    verify(((n,),) + inner, expr, extrapolate(samples, n))


if __name__ == "__main__":
    coefficients()
    boundaries()
    for seed in range(960):
        small(seed)
    large()
    print("All identities, boundaries, 960 seeded cases and large examples passed.")
