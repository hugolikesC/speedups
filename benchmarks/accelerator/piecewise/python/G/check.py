"""Literal comparisons, independent integer identities and boundary cases."""

from math import comb
import operator
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


TESTS = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
         "!=": operator.ne, ">=": operator.ge, ">": operator.gt}
OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def value(tree, x):
    if tree == "x":
        return x
    if type(tree) is int:
        return tree
    if tree[0] == "if":
        _, relation, a, b, c, yes, no = tree
        condition = TESTS[relation](a*x*x + b*x + c, 0)
        return value(yes if condition else no, x)
    op, left, right = tree
    return OPS[op](value(left, x), value(right, x))


def shape(tree):
    if tree == "x":
        return 1, 1, 1
    if type(tree) is int:
        assert abs(tree) <= 1000000
        return 1, 1, 0
    assert type(tree) is tuple
    if tree[0] == "if":
        assert len(tree) == 7 and tree[1] in TESTS
        assert all(type(t) is int and abs(t) <= 10**30 for t in tree[2:5])
    else:
        assert len(tree) == 3 and tree[0] in OPS
    a, b, c = shape(tree[-2])
    d, e, f = shape(tree[-1])
    return a+d+1, max(b, e)+1, c+f if tree[0] == "*" else max(c, f)


def verify(n, expr, expected=None):
    count, depth, degree = shape(expr)
    assert count <= 95 and depth <= 24 and degree <= 8
    assert 0 <= n <= 10**15
    if expected is None:
        assert n <= 64
        expected = sum(value(expr, x) for x in range(n))
    result = solve(n, expr)
    assert type(result) is int and result == expected, (n, expr, expected, result)


def power(k):
    tree = 1
    for _ in range(k):
        tree = ("*", tree, "x")
    return tree


def random_tree(rng, depth, degree):
    if depth == 1 or rng.randrange(7) == 0:
        if degree and rng.randrange(2):
            return "x"
        return rng.choice((-1000000, -7, 0, 1, 4, 1000000))
    tag = rng.choice(("+", "-", "*", "if", "if", "if"))
    if tag == "if":
        j, k = rng.randrange(-9, 35), rng.randrange(-9, 35)
        fields = rng.choice(((1, -j-k, j*k), (-2, 2*(j+k), -2*j*k),
                             (0, j, -k), (0, 0, 0), (4, -4*j, j*j-1),
                             (j, -2*k, rng.randint(-120, 120))))
        return ("if", rng.choice(tuple(TESTS)), *fields,
                random_tree(rng, depth-1, degree), random_tree(rng, depth-1, degree))
    share = rng.randrange(degree+1) if tag == "*" else degree
    return (tag, random_tree(rng, depth-1, share),
            random_tree(rng, depth-1, degree-share if tag == "*" else degree))


def staircase(low, high):
    if high == low+1:
        return low
    mid = (low+high)//2
    return ("if", "<", 0, 1, -mid, staircase(low, mid), staircase(mid, high))


def small():
    equations = ((0, 0, 0), (0, 0, -4), (0, 0, 3), (0, 5, -15), (0, -2, 9),
                 (1, 0, 0), (1, -1, 0), (-1, 1, 0), (3, -3, 1), (-3, 3, -1),
                 (1, -8, 16), (-1, 8, -16), (1, -9, 20), (-1, 9, -20),
                 (1, -9, 14), (2, -7, 3), (-2, 7, -3), (1, 3, -10),
                 (6, -7, 2), (2, -3, 1), (10**30, -10**30, 1))
    for op in TESTS:
        for abc in equations:
            gate = ("if", op, *abc, ("-", 7, ("*", 3, "x")), -17)
            for n in (0, 1, 2, 5, 11):
                verify(n, gate)
    for k in range(9):
        for n in (1, 2, 4, 7, 23):
            verify(n, power(k))
    left = ("if", "==", -1, 13, -36, ("-", "x", 1), 8)
    right = ("if", "<=", 1, -12, 27, ("*", "x", "x"), -5)
    verify(19, ("*", left, right))
    verify(19, ("-", ("*", left, right), ("*", right, left)))
    verify(48, staircase(0, 48))
    rng = Random(419271)
    for _ in range(480):
        verify(rng.randrange(35), random_tree(rng, 6, 8))


def large():
    n = 10**15
    # Newton's forward differences give the eighth-power sum from nine
    # samples. Summing the binomial basis advances its lower index by one.
    column = [i**8 for i in range(9)]
    answer = 0
    for i in range(9):
        answer += column[0]*comb(n, i+1)
        column = [b-a for a, b in zip(column, column[1:])]
    verify(n, power(8), answer)

    verify(n, ("if", "==", 1, -n, n-1, power(8), -3), 1+(n-1)**8-3*(n-2))
    a, b = n//3, n-4
    verify(n, ("if", ">=", -1, a+b, -a*b, ("-", 13, ("*", 7, "x")), 0),
           13*(b-a+1) - 7*((a+b)*(b-a+1)//2))
    # On the open interval, the falling factorial equals 8! times C(x,8).
    falling = 1
    for i in range(8):
        falling = ("*", falling, ("-", "x", i))
    verify(n, ("if", "<", 1, -a-b, a*b, falling, 0),
           40320 * (comb(b, 9) - comb(a+1, 9)))
    k = n-9
    verify(n, ("if", "<", 1, 0, 1-k*k, 5, -2), 7*k-2*n)
    verify(n-1, ("if", "!=", -1, 2*k, -k*k, 1, power(7)), n-2+k**7)
    verify(n, ("if", "==", 1, -2*k-1, k*(k+1), "x", 0), 2*k+1)
    verify(n, ("if", "<=", 10**30, -10**30, 1, -7, 2), 2*n)
    # The intersection of these two half-lines is exactly [a,b).
    verify(n-2, ("*", ("if", ">", 0, 2, 1-2*a, -3, 0),
                    ("if", "<", 0, 1, -b, 5, 0)), -15*(b-a))
    # Each equality contributes at two distinct points, even at depth 24.
    spikes = 0
    for i in range(1, 24):
        spikes = ("if", "==", 1, 1-n, i*(n-1-i), i, spikes)
    verify(n, spikes, 23*24)


if __name__ == "__main__":
    small()
    large()
