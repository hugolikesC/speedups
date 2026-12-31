"""Check the discrete antiderivatives and compare against literal loops."""

from math import comb, factorial
import os
from random import Random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from candidate import _forms, _moments, solve


def var(i):
    return ("var", i)


def product_of(factors):
    values = iter(factors)
    result = next(values)
    for factor in values:
        result = ("*", result, factor)
    return result


def falling(index, size):
    return product_of(("-", var(index), j) for j in range(size))


def shape(expr):
    if type(expr) is int:
        return 1, 1, 0
    if expr[0] == "var":
        return 1, 1, 1
    op, a, b = expr
    na, ha, da = shape(a)
    nb, hb, db = shape(b)
    return 1 + na + nb, 1 + max(ha, hb), da + db if op == "*" else max(da, db)


def oracle(bounds, expr):
    prefix = []
    remaining = 512

    def read(node):
        if type(node) is int:
            return node
        if node[0] == "var":
            return prefix[node[1]]
        op, a, b = node
        if op == "+":
            return read(a) + read(b)
        if op == "-":
            return read(a) - read(b)
        return read(a) * read(b)

    def nested(i):
        nonlocal remaining
        if i == len(bounds):
            return read(expr)
        row = bounds[i]
        stop = row[0]
        for k, x in enumerate(prefix):
            stop += x * row[k + 1]
        if stop > remaining:
            raise AssertionError("oracle work limit exceeded")
        remaining -= stop
        result = 0
        for x in range(stop):
            prefix.append(x)
            result += nested(i + 1)
            prefix.pop()
        return result

    return nested(0)


def compare(bounds, expr, expected=None):
    nodes, height, degree = shape(expr)
    assert nodes <= 63 and height <= 24 and degree + len(bounds) <= 10
    if expected is None:
        expected = oracle(bounds, expr)
    actual = solve(bounds, expr)
    assert type(actual) is int and actual == expected, (bounds, expr, actual, expected)


def identities():
    # For numerator F and denominator m, prove F(0) = 0 and the identity
    # F(x+1) - F(x) = m*x**k coefficient by coefficient.
    assert len(_forms()) == 10
    for n in range(13):
        actual = _moments(n, 9)
        assert list(actual) == [sum(i ** k for i in range(n)) for k in range(10)]
    for k, (m, terms) in enumerate(_forms()):
        assert m > 0 and all(1 <= power <= k + 1 for power, _ in terms)
        for j in range(k + 1):
            coefficient = sum(v * comb(power, j) for power, v in terms if power > j)
            assert coefficient == (m if j == k else 0)
        expr = product_of([var(0)] * k) if k else 1
        for n in range(13):
            compare(((n,),), expr)
        if k <= 8:
            expr = product_of([var(1)] * k) if k else 1
            for row in ((0, 1), (1, 1), (2, 1), (1, 8), (4, 0)):
                compare(((5,), row), expr)
        if k <= 7:
            expr = product_of([var(2)] * k) if k else 1
            for c in range(3):
                compare(((4,), (2, 0), (c, 1, 0)), expr)
                compare(((1,), (4, 8), (c, 3, 1)), expr)


def randomized():
    rng = Random(355642)
    tested = 0
    while tested < 600:
        d = 1 + tested % 5
        mode = (tested // 5) % 6
        bounds = []
        maxima = []
        work, width = 0, 1
        for i in range(d):
            base = rng.randrange(1, 5) if i == 0 else rng.randrange(4)
            if mode == 0:
                factors = [0] * i
                base = rng.randrange(1, 4)
            elif mode == 1 and i:
                factors = [0] * i
                factors[rng.randrange(i)] = 1
                base = rng.randrange(2)
            else:
                factors = [rng.choice((0, 0, 0, 1, 1, 2, 3, 8)) for _ in range(i)]
            bounds.append((base, *factors))
            high = base + sum(v * w for v, w in zip(factors, maxima))
            width *= high
            work += width
            maxima.append(max(0, high - 1))
        if work > 240:
            continue

        def tree(limit, layers):
            if layers == 0 or rng.randrange(5) == 0:
                if not limit or rng.randrange(4) == 0:
                    return rng.choice((-1000000, -5, -1, 0, 1, 7, 1000000))
                return var(rng.randrange(d))
            op = rng.choice(("+", "-", "*", "*"))
            if op == "*":
                split = rng.randrange(limit + 1)
                return op, tree(split, layers - 1), tree(limit - split, layers - 1)
            left = tree(limit, layers - 1)
            right = left if rng.randrange(6) == 0 else tree(limit, layers - 1)
            return op, left, right

        expr = tree(10 - d, 4)
        if tested % 11 == 0:
            expr = product_of([var(rng.randrange(d))] * (10 - d))
        compare(tuple(bounds), expr)
        tested += 1


def corners():
    x, y, z = var(0), var(1), var(2)
    compare(((0,),), -7)
    compare(((1,), (0, 8), (4, 2, 1)), ("+", x, 11))
    compare(((1,), (1, 8), (1, 6, 1)), ("-", y, 11))
    compare(((1,), (4, 3), (2, 7, 1)), ("*", ("-", x, z), ("+", y, y)))
    compare(((4,), (0, 1), (0, 2, 1)), ("-", ("*", x, z), ("*", z, x)))
    compare(((4,), (2, 0), (0, 1, 3)), ("-", ("*", y, z), 4))
    terms = x
    for i in range(1, 5):
        terms = ("+", terms, var(i))
    compare(((2,), (2, 0), (2, 0, 0), (2, 0, 0, 0), (0, 1, 1, 1, 1)),
            product_of([terms] * 5))
    # 32 leaves, 63 nodes and height 24.
    deep = ("+", x, 1)
    for _ in range(8):
        deep = ("-", deep, ("*", 3, x))
    for _ in range(14):
        deep = ("+", deep, -2)
    assert shape(deep) == (63, 24, 1)
    compare(((7,),), deep)


def huge():
    n = 10 ** 15
    # Falling factorials count ordered choices below the last index.
    compare(((n,),), falling(0, 9), factorial(9) * comb(n, 10))
    compare(((n,), (0, 1)), falling(1, 8), factorial(8) * comb(n, 10))
    compare(((n,), (1, 1)), falling(1, 8), factorial(8) * comb(n + 1, 10))
    compare(((n,), (2, 1)), falling(1, 8), factorial(8) * comb(n + 2, 10))
    chain = ((n,), (0, 1), (0, 0, 1), (0, 0, 0, 1), (0, 0, 0, 0, 1))
    compare(chain, falling(4, 5), factorial(5) * comb(n, 10))

    # The first s odd integers sum to s squared. Expand (c + 8i + 7j)^2.
    m, c = n - 17, n - 53
    sx, sy = comb(n, 2), comb(m, 2)
    xx, yy = sx * (2 * n - 1) // 3, sy * (2 * m - 1) // 3
    expected = (c * c * n * m + 64 * m * xx + 49 * n * yy
                + 16 * c * m * sx + 14 * c * n * sy + 112 * sx * sy)
    compare(((n,), (m, 0), (c, 8, 7)), ("+", ("*", 2, var(2)), 1), expected)

    first = ("-", var(0), var(1))
    second = ("-", var(2), var(3))
    box = ((n,), (n, 0), (n, 0, 0), (n, 0, 0, 0))
    compare(box, product_of((-3, first, first, second, second)),
            -3 * (n * n * (n * n - 1) // 6) ** 2)
    compare(((n,), (0, 0), (n, 8, 8)), ("-", var(2), -7), 0)


if __name__ == "__main__":
    identities()
    randomized()
    corners()
    huge()
