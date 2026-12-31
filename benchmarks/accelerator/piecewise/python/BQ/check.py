"""Literal small comparisons and independent large identities."""

from math import comb
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


OPS = ("<", "<=", "==", "!=", ">=", ">")


def literal(expr, x):
    if type(expr) is int:
        return expr
    if expr == "x":
        return x
    if expr[0] == "if":
        _, op, a, b, c, yes, no = expr
        value = a * x * x + b * x + c
        truth = (value < 0, value <= 0, value == 0, value != 0, value >= 0, value > 0)
        return literal(yes if truth[OPS.index(op)] else no, x)
    op, left, right = expr
    a, b = literal(left, x), literal(right, x)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    return a * b


def shape(expr):
    if type(expr) is int:
        assert abs(expr) <= 10**6
        return 1, 1, 0
    if expr == "x":
        return 1, 1, 1
    assert type(expr) is tuple
    if expr[0] == "if":
        assert len(expr) == 7 and expr[1] in OPS
        assert all(type(c) is int and abs(c) <= 10**30 for c in expr[2:5])
    else:
        assert len(expr) == 3 and expr[0] in ("+", "-", "*")
    size, depth, degree = shape(expr[-2])
    count, height, other = shape(expr[-1])
    return (size + count + 1, max(depth, height) + 1,
            degree + other if expr[0] == "*" else max(degree, other))


def verify(n, expr, want=None):
    size, depth, degree = shape(expr)
    assert 0 <= n <= 10**15 and size <= 95 and depth <= 24 and degree <= 8
    if want is None:
        assert n <= 48
        want = sum(literal(expr, x) for x in range(n))
    got = solve(n, expr)
    assert type(got) is int and got == want, (n, expr, got, want)


def power(expr, degree):
    out = 1
    for _ in range(degree):
        out = ("*", out, expr)
    return out


def small():
    guards = (
        (0, 0, 0), (0, 0, -9), (0, 0, 5), (0, 1, 0), (0, -3, 13),
        (0, 4, -12), (0, -1, 6), (1, -7, 12), (-1, 7, -12),
        (1, -6, 9), (-1, 6, -9), (1, 0, 1), (-2, 0, -1),
        (16, -16, 3), (4, -24, 35), (2, -5, 2), (-2, 5, -2),
        (1, -7, 0), (3, -4, 1), (10**30, -10**30, 0),
        (2, -7, 5), (4, -4, 1), (-1, 0, 0),
    )
    count = 0
    for rule in OPS:
        for guard in guards:
            test = ("if", rule, *guard, ("-", -13, ("*", "x", "x")), ("+", 1, "x"))
            for n in (0, 1, 2, 4, 7, 13):
                verify(n, test)
                count += 1
    for degree in range(9):
        for n in range(12):
            verify(n, power("x", degree))
            count += 1

    rng = Random(601127)

    def switch(yes, no):
        u, v = rng.randint(-4, 35), rng.randint(-4, 35)
        scale = rng.choice((-7, -1, 1, 3))
        return ("if", rng.choice(OPS), scale, -scale * (u + v),
                scale * u * v + rng.randint(-1, 1), yes, no)

    for trial in range(320):
        n = rng.randint(0, 40)
        x2 = ("*", "x", "x")
        signed = ("-", rng.randint(-10, 10), x2)
        a = switch(signed, switch(x2, -7))
        b = switch(("+", "x", 2), signed)
        product = ("*", a, b)
        expr = ("*", product, product) if trial % 2 else ("-", product, switch(a, b))
        verify(n, expr)
        count += 1
    shared = ("if", "==", 1, -22, 117, power("x", 7), -1000000)
    verify(36, ("-", shared, shared))
    verify(36, ("*", ("-", shared, shared), ("+", "x", 4)))
    verify(36, ("*", shared, ("if", ">=", 0, 1, -9, "x", -17)))
    return count + 3


def large():
    n = 10**15
    a, b = n - 3, n - 2
    # Adjacent integral roots in a domain much larger than their gap.
    verify(n, ("if", "==", 1, -a-b, a*b, power("x", 8), -7),
           a**8 + b**8 - 7*(n-2))

    # Positive only within half a unit of k. A negative leading coefficient.
    k = n // 2
    verify(n, ("if", ">", -4, 8*k, 1-4*k*k, "x", -1), k - (n-1))
    verify(n, ("if", "!=", -1, 2*a, -a*a, 6, -8), 6*(n-1) - 8)

    # Both real roots are strictly between adjacent integers.
    r = n // 10
    verify(n, ("if", "<=", 80, -80*(2*r+1), 80*r*(r+1)+1, 31, -2), -2*n)

    # An eighth falling power sums by the hockey-stick identity.
    falling = "x"
    for i in range(1, 8):
        falling = ("*", falling, ("-", "x", i))
    lo, mid, hi = n // 5, n // 2, n - 4
    verify(n, ("if", "<", 1, -lo-hi, lo*hi, falling, 0),
           40320 * (comb(hi, 9) - comb(lo+1, 9)))

    # Overlap two partitions, once with a shared edge.
    window = ("if", "<=", 1, -lo-hi, lo*hi, 7, -4)
    for split in (lo, mid):
        step = ("if", ">=", 0, -3, 3*split-1, -3, 5)
        verify(n, ("*", window, step),
               12*lo - 21*(split-lo) + 35*(hi+1-split) - 20*(n-hi-1))

    # The forward difference collapses to a single endpoint difference.
    verify(n, ("-", power(("+", "x", 1), 8), power("x", 8)), n**8)

    # A full 95-node expression giving 48 equal-width tariff bands.
    width = n // 48

    def bands(start, end):
        if end - start == 1:
            return start - 24
        cut = (start + end) // 2
        return ("if", "<", 0, 1, -cut*width, bands(start, cut), bands(cut, end))

    verify(48 * width, bands(0, 48), -24 * width)


if __name__ == "__main__":
    checks = small()
    large()
    print(f"Passed {checks} literal comparisons and nine large identities.")
