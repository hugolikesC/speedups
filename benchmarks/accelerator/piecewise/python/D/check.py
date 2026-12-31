"""Independent literal and combinatorial checks for piecewise cost totals."""

from math import comb, factorial
import operator
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


TESTS = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
         "!=": operator.ne, ">=": operator.ge, ">": operator.gt}
ARITH = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def literal(expr, x):
    if type(expr) is int:
        return expr
    if expr == "x":
        return x
    if expr[0] == "if":
        _, relation, a, b, c, yes, no = expr
        choose = TESTS[relation](a*x*x + b*x + c, 0)
        return literal(yes if choose else no, x)
    op, left, right = expr
    return ARITH[op](literal(left, x), literal(right, x))


def size(expr):
    if type(expr) is int:
        assert abs(expr) <= 10**6
        return 0, 1, 1
    if expr == "x":
        return 1, 1, 1
    if expr[0] == "if":
        assert all(type(v) is int and abs(v) <= 10**30 for v in expr[2:5])
    dl, nl, hl = size(expr[-2])
    dr, nr, hr = size(expr[-1])
    degree = dl + dr if expr[0] == "*" else max(dl, dr)
    return degree, nl + nr + 1, max(hl, hr) + 1


def verify(n, expr, expected):
    d, count, depth = size(expr)
    assert d <= 8 and count <= 95 and depth <= 24
    actual = solve(n, expr)
    assert type(actual) is int and actual == expected, (n, expr, actual, expected)


def random_expr(rng, depth, degree):
    if not depth or not rng.randrange(6):
        if degree and rng.randrange(2):
            return "x"
        return rng.choice((-10**6, -7, 0, 1, 5, 10**6))
    kind = rng.choice(("+", "-", "*", "*", "if", "if", "if"))
    budget = rng.randint(0, degree) if kind == "*" else degree
    left = random_expr(rng, depth - 1, budget)
    right = random_expr(rng, depth - 1, degree - budget if kind == "*" else degree)
    if kind != "if":
        return kind, left, right
    u, v = rng.randint(-4, 30), rng.randint(-4, 30)
    sign = rng.choice((-1, 1))
    a, b, c = rng.choice(((1, -u-v, u*v), (0, 1, -u), (0, 0, 0),
                         (4, -8*u, 4*u*u-1), (2, -2*u-1, u),
                         (1, -2*u, u*u), (2, -v, u)))
    return kind, rng.choice(tuple(TESTS)), sign*a, sign*b, sign*c, left, right


def full_tree():
    # The two conditional chains disagree on alternating isolated indices.
    square = ("*", "x", "x")
    left = square
    right = ("*", ("*", square, square), square)
    for i in range(21):
        u, v = 4*i+1, 4*i+3
        left = ("if", "!=", 1, -u-v, u*v, left, -i-1)
    for i in range(19):
        right = ("if", "!=", 0, 1, -(4*i+2), right, i+1)
    expr = ("*", left, right)
    assert size(expr) == (8, 95, 24)
    return expr


def small_checks():
    big = 10**30
    rules = ((0, 0, 0), (0, 0, 7), (0, 1, 0), (0, 2, -7),
             (0, 7, -35), (0, big, 1), (1, 0, 0), (1, 2, 1),
             (1, -4, 5), (1, -4, 4), (1, -9, 20), (1, -18, 0),
             (2, -7, 3), (2, -5, 3), (4, -8, 3), (4, -8, 1),
             (big, -big, -1), (big, -big, 0), (big, -big, 1),
             (1, -29, 28), (1, -32, 31), (1, 0, -4))
    count = 0
    for rel in TESTS:
        for a, b, c in rules:
            for sign in (-1, 1):
                expr = ("if", rel, sign*a, sign*b, sign*c,
                        ("+", ("*", "x", 3), 7), ("-", -11, ("*", "x", "x")))
                for n in (0, 1, 2, 7, 31):
                    verify(n, expr, sum(literal(expr, x) for x in range(n)))
                    count += 1
    rng = Random(9827)
    for _ in range(400):
        expr = random_expr(rng, 5, 8)
        n = rng.randint(1, 36)
        verify(n, expr, sum(literal(expr, x) for x in range(n)))
        count += 1

    high = "x"
    for _ in range(7):
        high = ("*", high, "x")
    a = ("if", "<=", 1, -10, 9, high, ("-", 0, high))
    b = ("if", "==", 1, -12, 32, high, 0)
    for expr in (high, ("-", a, a), ("-", a, b), ("+", b, ("-", 0, b)),
                 ("*", ("-", high, high), -999999)):
        for n in (3, 5, 8, 9, 10, 21):
            verify(n, expr, sum(literal(expr, x) for x in range(n)))
            count += 1
    expr = full_tree()
    for n in (0, 1, 2, 37, 77, 84, 90):
        verify(n, expr, sum(literal(expr, x) for x in range(n)))
        count += 1
    return count


def long_checks():
    n = 10**15
    # Falling factorials sum by the hockey-stick identity.
    falling = "x"
    for j in range(1, 8):
        falling = ("*", falling, ("-", "x", j))
    verify(n, falling, factorial(8) * comb(n, 9))

    # A pair of consecutive exact roots at the upper end.
    u, v = n - 2, n - 1
    verify(n, ("if", "==", 1, -u-v, u*v, ("*", "x", "x"), -5),
           u*u + v*v - 5*(n-2))

    # The positive interval between half-integer roots contains only t.
    t = n // 3
    verify(n, ("if", ">", -4, 8*t, 1-4*t*t, ("*", "x", "x"), 1),
           n-1 + t*t)

    # This linear root is only 1 / scale past an integer.
    scale, k = n + 3, n // 2
    verify(n, ("if", ">=", 0, -scale, scale*k+1, ("-", "x", 7), -3),
           k*(k+1)//2 - 7*(k+1) - 3*(n-k-1))

    # A downward square touches zero at the last available index.
    verify(n, ("if", "!=", -1, 2*v, -v*v, -7, "x"), -7*v + v)

    # Four pieces from the product of two differently partitioned expressions.
    m, k = 2*n//3, n//4
    inside = ("if", "<", 1, -m, 0, "x", -2)
    higher = ("if", ">", 0, 2, -2*k, 3, -1)
    verify(n, ("*", inside, higher),
           2 - comb(k+1, 2) + 3*(comb(m, 2)-comb(k+1, 2)) - 6*(n-m))

    # An isolated flat minimum between two very large coefficients.
    verify(n-1, ("if", "<=", 10**30, -(10**30), -1, -21, 2), -42 + 2*(n-3))

    # Independent finite differences of each power, without the solver's formulas.
    power = 1
    for k in range(9):
        if k:
            power = ("*", power, "x")
        length = n - k
        column = [j**k for j in range(k+1)]
        expected = 0
        for order in range(k+1):
            expected += column[0] * comb(length, order+1)
            column = [right-left for left, right in zip(column, column[1:])]
        verify(length, power, expected)
    # Correct the degree-eight total above at each of the 61 exceptional indices.
    for i in range(21):
        for x in (4*i + 1, 4*i + 3):
            expected += (-i - 1)*x**6 - x**8
    for i in range(19):
        x = 4*i + 2
        expected += (i + 1)*x**2 - x**8
    verify(length, full_tree(), expected)
    return 17


if __name__ == "__main__":
    print(f"Passed {small_checks()} literal checks and {long_checks()} analytical checks.")
