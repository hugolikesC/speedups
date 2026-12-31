"""Pointwise checks and independent large polynomial identities."""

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
        p = a * x * x + b * x + c
        use = {"<": p < 0, "<=": p <= 0, "==": p == 0, "!=": p != 0,
               ">=": p >= 0, ">": p > 0}
        return literal(yes if use[op] else no, x)
    left = literal(expr[1], x)
    right = literal(expr[2], x)
    if expr[0] == "+":
        return left + right
    if expr[0] == "-":
        return left - right
    assert expr[0] == "*"
    return left * right


def shape(expr):
    if type(expr) is int:
        assert abs(expr) <= 10**6
        return 0, 1, 1
    if type(expr) is str:
        assert expr == "x"
        return 1, 1, 1
    assert type(expr) is tuple
    if expr[0] == "if":
        _, op, a, b, c, left, right = expr
        assert op in OPS and all(type(v) is int and abs(v) <= 10**30 for v in (a, b, c))
    else:
        op, left, right = expr
        assert op in ("+", "-", "*")
    dl, hl, nl = shape(left)
    dr, hr, nr = shape(right)
    return (dl + dr if expr[0] == "*" else max(dl, dr)), max(hl, hr) + 1, nl + nr + 1


def power(base, degree):
    expr = 1
    for _ in range(degree):
        expr = ("*", expr, base)
    return expr


def verify(n, expr, expected=None):
    assert type(n) is int and 0 <= n <= 10**15
    degree, depth, nodes = shape(expr)
    assert degree <= 8 and depth <= 24 and nodes <= 95
    if expected is None:
        assert n <= 50
        expected = sum(literal(expr, x) for x in range(n))
    result = solve(n, expr)
    assert type(result) is int and result == expected, (n, expr, expected, result)


def short_checks():
    triples = (
        (0, 0, 0), (0, 0, 1), (0, 0, -1), (0, 1, 0), (0, -1, 6),
        (0, 3, -11), (0, -7, 16), (1, 0, 0), (1, 0, 1), (1, 0, -25),
        (1, -10, 25), (-1, 10, -25), (1, -11, 30), (1, -12, 35),
        (-2, 20, -32), (3, -22, 7), (4, -24, 35), (9, -6, 1),
        (-7, -2, -1), (8, -29, 17), (10**30, -10**30, 0),
    )
    count = 0
    for op in OPS:
        for a, b, c in triples:
            expr = ("if", op, a, b, c, ("+", "x", 23), ("-", -8, ("*", "x", "x")))
            for n in (0, 1, 2, 6, 7, 12, 30):
                verify(n, expr)
                count += 1

    rng = Random(7165)
    for _ in range(260):
        expr = rng.randint(-3, 3)
        for _ in range(rng.randint(1, 4)):
            l, r = rng.randint(-7, 25), rng.randint(-7, 25)
            a = rng.randint(-4, 4)
            b = -a * (l + r) if a else rng.randint(-9, 9)
            c = (a * l * r if a else -b * r) + rng.randint(-2, 2)
            yes = ("+", ("*", rng.randint(-20, 20), "x"), rng.randint(-10, 10))
            no = ("-", ("*", "x", "x"), rng.randint(-40, 40))
            factor = ("if", rng.choice(OPS), a, b, c, yes, no)
            expr = ("*", expr, factor)
        alt = ("if", rng.choice(OPS), -1, 16, -55, -19, ("-", "x", 10))
        verify(rng.randint(1, 41), ("if", rng.choice(OPS), 1, -23, 76, expr, alt))
        count += 1
    assert count >= 370

    for degree in range(9):
        for n in (0, 1, 2, 3, 9, 24):
            verify(n, power(("-", "x", 17), degree))
    a = ("if", "==", 1, -12, 32, ("*", "x", 19), 0)
    b = ("if", "!=", -1, 10, -16, -3, 7)
    verify(19, ("-", ("*", a, b), ("*", b, a)))
    verify(25, ("*", ("-", a, a), power("x", 7)))
    verify(7, ("if", "<", 0, -1, 3, ("-", 9, "x"), ("+", 5, "x")))


def moments(n):
    # Telescope (x+1)^(k+1) - x^(k+1) to recover sum(x^k).
    sums = []
    for k in range(9):
        prior = sum(comb(k + 1, j) * v for j, v in enumerate(sums))
        sums.append((n**(k+1) - prior) // (k+1))
    return sums


def large_checks():
    n = 10**15
    for k, total in enumerate(moments(n)):
        verify(n, power("x", k), total)
    verify(n, ("-", power(("+", "x", 1), 8), power("x", 8)), n**8)

    # Repeated root, two distinct excluded roots, and a nonintegral root.
    r = n - 1
    verify(n, ("if", "==", 1, -2*r, r*r, power("x", 8), -4), r**8 - 4*r)
    a, b = n - 4, n - 1
    verify(n, ("if", "!=", 1, -a-b, a*b, ("*", "x", "x"), -7),
           moments(n)[2] - a*a - b*b - 14)
    verify(n, ("if", "==", 3, -3*r-1, r, -17, 4), 4*(n-1) - 17)

    # Only the midpoint and its two neighbors have positive values.
    m = n // 2
    verify(n - 1, ("if", ">", -1, 2*m, 2-m*m, ("+", power("x", 3), 5), 0),
           3*m**3 + 6*m + 15)
    verify(n, ("if", "<", 1, -2*m, m*m+1, 95, -3), -3*n)

    # Intersect the two supports and sum (x+9)(x-3) only there.
    l, r = n // 5, n - 9
    left = ("if", "<=", 1, -l-r, l*r, ("+", "x", 9), 0)
    right = ("if", ">=", 0, 1, -m, ("-", "x", 3), 0)
    end, start = moments(r + 1), moments(m)
    verify(n - 2, ("*", left, right),
           end[2] - start[2] + 6*(end[1] - start[1]) - 27*(r + 1 - m))
    verify(n - 3, ("if", ">=", -1, l+r, -l*r, power("x", 8), 0),
           end[8] - moments(l)[8])


def limit_checks():
    # A chain of 23 isolated overrides followed by a constant at depth 24.
    chain = 7
    for x in reversed(range(23)):
        chain = ("if", "==", 0, 1, -x, x - 40, chain)
    assert shape(chain)[1] == 24
    verify(39, chain)
    verify(10**15, chain, sum(range(-40, -17)) + 7 * (10**15 - 23))

    # Each summand contributes +weight at two integer roots and -weight
    # elsewhere. The balanced sum reaches the 95-node limit exactly.
    for n in (50, 10**15):
        parts = []
        for i in range(24):
            a, b, weight = i, n - i - 1, i + 1
            if i & 1:
                parts.append(("if", "!=", -1, a + b, -a*b, -weight, weight))
            else:
                parts.append(("if", "==", 1, -a-b, a*b, weight, -weight))
        while len(parts) > 1:
            pairs = [("+", a, b) for a, b in zip(parts[::2], parts[1::2])]
            parts = pairs + (parts[-1:] if len(parts) & 1 else [])
        expr = parts[0]
        assert shape(expr)[2] == 95
        if n == 50:
            verify(n, expr)
        else:
            verify(n, expr, (4 - n) * sum(range(1, 25)))


if __name__ == "__main__":
    short_checks()
    large_checks()
    limit_checks()
