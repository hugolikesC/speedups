"""Independent pointwise checks and analytical controls for long domains."""

import operator
import os
import sys
from math import comb
from random import Random

sys.path.insert(0, os.path.dirname(__file__))
from candidate import solve


REL = {
    "<": operator.lt, "<=": operator.le, "==": operator.eq,
    "!=": operator.ne, ">=": operator.ge, ">": operator.gt,
}
ARITH = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def literal(e, x):
    if not isinstance(e, tuple):
        return x if e == "x" else e
    if e[0] == "if":
        _, rel, a, b, c, yes, no = e
        active = REL[rel](a*x**2 + b*x + c, 0)
        return literal(yes if active else no, x)
    op, left, right = e
    return ARITH[op](literal(left, x), literal(right, x))


def shape(e):
    if type(e) is int:
        assert abs(e) <= 10**6
        return 0, 1, 1
    if e == "x":
        return 1, 1, 1
    if e[0] == "if":
        assert e[1] in REL and all(abs(i) <= 10**30 for i in e[2:5])
    else:
        assert e[0] in ARITH
    a, h, m = shape(e[-2])
    b, k, p = shape(e[-1])
    return (a+b if e[0] == "*" else max(a, b)), max(h, k)+1, m+p+1


def balanced(items, op="*"):
    if len(items) == 1:
        return items[0]
    mid = len(items)//2
    return op, balanced(items[:mid], op), balanced(items[mid:], op)


def random_cost(rng, depth, degree):
    if not depth or not rng.randrange(6):
        return "x" if degree and rng.randrange(2) else rng.choice((-99, 0, 7, 1000000))
    op = rng.choice(("+", "-", "*", "*", "if", "if"))
    d = depth - 1
    if op == "*":
        k = rng.randrange(degree + 1)
        return op, random_cost(rng, d, k), random_cost(rng, d, degree - k)
    left, right = random_cost(rng, d, degree), random_cost(rng, d, degree)
    if op != "if":
        return op, left, right
    a, b, c = rng.randrange(-4, 5), rng.randrange(-60, 61), rng.randrange(-100, 101)
    return op, rng.choice(tuple(REL)), a, b, c, left, right


def small_cases():
    overlap = ("if", "!=", 1, -8, 15, ("-", 4, "x"), 8)
    for relation in REL:
        for b in (-1, 1):
            yield 2, ("if", relation, 0, b, -b, -7, 13)
        for a in (-2, -1, 0, 1, 2):
            for b in (-4, -1, 0, 1, 4):
                for c in (-3, -1, 0, 1, 3):
                    # Shift the vertex of a quadratic by four positions.
                    test = ("if", relation, a, b-8*a, c-4*b+16*a, "x", -5)
                    yield 10, ("*", test, overlap)
    for n in range(14):
        yield n, 0
        yield n, "x"
        yield n, ("if", "==", 1, -6, 9, -5, 2)
        yield n, ("-", overlap, overlap)
        for degree in range(1, 9):
            yield n, balanced([("-", 3, ("*", 2, "x"))] * degree)

    # Switching children leaves the value unchanged at four. The new
    # child must nevertheless drive the update at six.
    yield 11, ("if", "<", 0, 1, -4, 3, ("if", "<", 0, 1, -6, 3, -1))
    yield 11, balanced(["x", -1000000] + [1000000]*46)
    yield 12, ("*", ("if", "<", 0, 1, -4, 0, 1), ("if", "<", 0, 1, -2, 3, -2))
    # The entire 95-node tree switches at a shared threshold.
    together = [("if", ">=", 0, i, -7*i, ("x" if i % 2 else -i), i)
                for i in range(1, 25)]
    yield 20, balanced(together, "+")
    chain = "x"
    for k in range(23, 0, -1):
        chain = "if", ">=", 0, 1, -k, chain, -k
    yield 32, chain
    rng = Random(782155)
    for _ in range(270):
        yield rng.randrange(26), random_cost(rng, 5, 8)


def long_cases():
    n = 10**15
    # The rising product at x counts 8! times C(x+8,8).
    rising = balanced([("+", "x", i) for i in range(1, 9)])
    yield n, rising, 40320 * comb(n+8, 9)

    # A large polynomial with just two nonconstant charges.
    r, s = n-900000, n-1
    rate = balanced([("-", ("*", 1000000, "x"), 999999)] * 8)
    spike = ("if", "==", 1, -r-s, r*s, rate, -11)
    yield n, spike, sum((1000000*i-999999)**8 for i in (r, s)) - 11*(n-2)

    # Nearly coincident switches allow exactly one common index.
    m = n-9
    left = ("if", "<", 1, 0, -m*m-1, balanced([("+", "x", 7)]*4), 0)
    right = ("if", ">=", 1, 0, -m*m, balanced([("-", "x", 3)]*4), 0)
    yield n-4, ("*", left, right), (m+7)**4 * (m-3)**4

    # Changes in an inactive branch, followed by simultaneous switches.
    u, v = n//5, 3*n//5
    child = ("if", ">=", 0, 1, -u, ("if", "==", 0, 1, -v, -2, 7), 11)
    tree = ("if", ">=", 0, 1, -v, child, ("if", "<", 0, 1, -v, 3, 9))
    yield n, tree, 3*v - 2 + 7*(n-v-1)

    # A downward parabola touches zero just once.
    sign = ("if", ">=", -1, 2*r, -r*r, -1, 1)
    yield n, ("*", sign, ("*", "x", "x")), 2*comb(n, 3) + comb(n, 2) - 2*r*r

    # The roots differ from +1 and -1 by less than a unit in 10**29.
    limit = 10**30
    yield n-1, ("if", "<=", limit-1, 0, -limit, 17, 0), 34
    yield n, ("if", "!=", 4, -4*s, s*s, -999999, 42), -999999*n
    yield n, ("if", ">", 0, -n, n*r-1, ("+", "x", 1), 0), comb(r+1, 2)

    # Both signs of a change whose constant coefficient is only four
    # units below half a radix digit in absolute value.
    for direction in (-1, 1):
        affine = ("+", 524286, "x")
        minus = ("*", -1, affine)
        a, b = (affine, minus) if direction == 1 else (minus, affine)
        prefix = 524286*u + comb(u, 2)
        whole = 524286*n + comb(n, 2)
        yield n, ("if", "<", 0, 1, -u, a, b), direction*(2*prefix - whole)


def verify(n, expr, expected):
    degree, depth, size = shape(expr)
    assert 0 <= n <= 10**15 and degree <= 8 and depth <= 24 and size <= 95
    answer = solve(n, expr)
    assert type(answer) is int and answer == expected, (n, expr, answer, expected)


def main():
    short = long = 0
    for n, expr in small_cases():
        verify(n, expr, sum(literal(expr, x) for x in range(n)))
        short += 1
    for case in long_cases():
        verify(*case)
        long += 1
    assert short >= 370 and long >= 5
    print("Passed", short, "literal comparisons and", long, "analytical controls.")


if __name__ == "__main__":
    main()
