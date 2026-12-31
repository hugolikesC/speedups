"""Independent direct sums, overlapping transitions and analytic totals."""

import sys
from math import comb
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


RELATIONS = ("<", "<=", "==", "!=", ">=", ">")


def literal(tree, x):
    if type(tree) is int:
        return tree
    if tree == "x":
        return x
    if tree[0] == "if":
        _, op, a, b, c, yes, no = tree
        val = a * x**2 + b * x + c
        truth = (val < 0, val <= 0, val == 0, val != 0, val >= 0, val > 0)
        return literal(yes if truth[RELATIONS.index(op)] else no, x)
    op, left, right = tree
    a, b = literal(left, x), literal(right, x)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    assert op == "*"
    return a * b


def product(items):
    if not items:
        return 1
    if len(items) == 1:
        return items[0]
    mid = len(items) // 2
    return ("*", product(items[:mid]), product(items[mid:]))


def power(k):
    return product(["x"] * k)


def large_terms(split):
    # Exactly 95 nodes. The entire leading coefficient changes sign.
    sign = ("if", "<", 0, 1, -split, 1000000, -1000000)
    return product([sign] + [1000000] * 38 + ["x"] * 8)


def draw(rng, depth, degree):
    if not depth or rng.randrange(7) == 0:
        if degree and rng.randrange(3):
            return "x"
        return rng.choice((-1000000, -7, -1, 0, 1, 6, 1000000))
    kind = rng.choice(("if", "if", "*", "*", "-", "+"))
    if kind == "if":
        i, j = rng.randrange(-1, 11), rng.randrange(-1, 11)
        a = rng.choice((-7, -1, 0, 1, 2))
        if a:
            b = -a * (i + j)
            c = a * i * j + rng.choice((-1, 0, 0, 0, 1))
        else:
            b = rng.choice((-3, 0, 2))
            c = -b * i
        return ("if", rng.choice(RELATIONS), a, b, c,
                draw(rng, depth - 1, degree), draw(rng, depth - 1, degree))
    l = r = degree
    if kind == "*":
        l = rng.randrange(degree + 1)
        r -= l
    return (kind, draw(rng, depth - 1, l), draw(rng, depth - 1, r))


def short_cases():
    yield 12, ("if", "<", 0, 1, -10, ("*", 2, "x"), 25)
    for op in RELATIONS:
        for a in range(-2, 3):
            for b in (-9, -4, -1, 0, 1, 4, 9):
                for c in (-7, -1, 0, 1, 7):
                    yield 14, ("if", op, a, b, c, ("-", power(2), 17), -9)
        for scale in (-10**28, 10**28):
            for offset in (-1, 0, 1):
                yield 18, ("if", op, scale, -10 * scale, 25 * scale + offset,
                           power(8), ("-", 0, power(8)))

    # Both the selected and hidden children can switch with their parent.
    first = ("if", "==", 1, -11, 30, ("-", "x", 11), 3)
    second = ("if", "<", 0, 1, -5, 4, power(3))
    left = ("if", ">=", 0, 1, -5, first, second)
    right = ("if", "!=", -1, 10, -25, second, first)
    for n in range(19):
        yield n, ("*", left, right)
        yield n, ("-", ("*", left, right), ("*", right, left))
        yield n, large_terms(7)
        for k in range(9):
            yield n, power(k)

    rng = Random(472618)
    for _ in range(280):
        yield rng.randrange(4, 30), draw(rng, 5, 8)


def power_total(n, k):
    # Telescope (x+1)^(j+1) - x^(j+1) to recover each lower moment.
    sums = []
    for j in range(k + 1):
        lower = sum(comb(j + 1, i) * s for i, s in enumerate(sums))
        sums.append((n ** (j + 1) - lower) // (j + 1))
    return sums[-1]


def long_cases():
    n = 10**15
    for degree in range(9):
        yield n - degree, power(degree), power_total(n - degree, degree)

    split = n // 3
    signed = 2 * power_total(split, 8) - power_total(n, 8)
    yield n, large_terms(split), 10**234 * signed

    lo, hi = n // 4, n - 17
    inside = ("if", "<", 1, -(lo + hi), lo * hi, "x", 0)
    spike = ("if", "!=", 1, -lo - hi, (lo + 1) * (hi - 1), 1, 0)
    yield n, ("*", inside, spike), (hi - lo - 3) * (hi + lo) // 2

    last = n - 1
    tangent = ("if", "==", -1, 2 * last, -last * last, power(8), -1)
    yield n, tangent, last**8 - last

    mid = n // 2
    small = ("if", "<", 4, -8 * mid, 4 * mid**2 - 1, power(4), 0)
    yield n, small, mid**4

    # Strictly between two nearby roots. Both endpoints have value one.
    u, v = n - 31, n - 3
    narrow = ("if", "<", 1, -u - v, u * v + 1, power(7), -2)
    yield n, narrow, power_total(v, 7) - power_total(u + 1, 7) - 2 * (n - v + u + 1)

    falling = product([("-", "x", i) for i in range(8)])
    yield n, falling, 40320 * comb(n, 9)
    yield n, ("if", ">", 1, -(10**30), 10**30, "x", 0), 1


def isolated_cases():
    # One nonzero position per call prevents opposite errors from cancelling.
    n = 10**15
    k = n - 4
    coefficients = (
        (1, -2 * k - 1, k * (k + 1)),
        (-1, 2 * k, -(k**2)),
        (1, -2 * k, k**2 - 1),
        (-1, 2 * k + 1, -k * (k + 1) - 1),
        (0, n, -n * k + 1),
        (0, -n, n * k - 1),
    )
    for op in RELATIONS:
        for abc in coefficients:
            gate = ("if", op, *abc, power(8), ("-", 0, power(7)))
            for x in range(k - 2, n):
                mask = ("if", "==", 0, 1, -x, 1, 0)
                yield n, ("*", mask, gate), literal(gate, x)


def verify(n, expr, expected):
    got = solve(n, expr)
    assert type(got) is int and got == expected, (n, expr, got, expected)


if __name__ == "__main__":
    for short, (n, expr) in enumerate(short_cases(), 1):
        verify(n, expr, sum(literal(expr, i) for i in range(n)))
    for wide, (n, expr, expected) in enumerate(long_cases(), 1):
        verify(n, expr, expected)
    for isolated, (n, expr, expected) in enumerate(isolated_cases(), 1):
        verify(n, expr, expected)
    print(short, "direct comparisons,", wide, "analytic totals and",
          isolated, "isolated positions passed")
