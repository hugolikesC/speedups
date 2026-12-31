"""Compare the solver with literal execution and independently known totals."""

import operator
from math import comb
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul}
TESTS = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
         "!=": operator.ne, ">=": operator.ge, ">": operator.gt}


def literal(expr, x):
    if type(expr) is int:
        return expr
    if expr == "x":
        return x
    if expr[0] == "if":
        _, op, a, b, c, yes, no = expr
        take = TESTS[op](a * x**2 + b * x + c, 0)
        return literal(yes if take else no, x)
    op, left, right = expr
    return OPS[op](literal(left, x), literal(right, x))


def check_answer(n, expr, expected):
    result = solve(n, expr)
    assert type(result) is int and result == expected, (n, expr, result, expected)


def power(k):
    expr = 1
    for _ in range(k):
        expr = ("*", expr, "x")
    return expr


def band(op, lo, hi, yes, no, scale=1):
    return ("if", op, scale, -scale * (lo + hi), scale * lo * hi, yes, no)


def varied(rng, depth, degree):
    if depth == 0:
        return "x" if degree and rng.randrange(2) else rng.randint(-7, 7)
    op = rng.choice(("+", "-", "*", "if", "if"))
    if op == "if":
        u, v = rng.randint(-5, 22), rng.randint(-5, 22)
        scale = rng.choice((-4, -1, 1, 3))
        return ("if", rng.choice(tuple(TESTS)), scale, -scale * (u + v),
                scale * u * v + rng.randint(-2, 2),
                varied(rng, depth - 1, degree), varied(rng, depth - 1, degree))
    if op == "*":
        split = rng.randint(0, degree)
        return (op, varied(rng, depth - 1, split), varied(rng, depth - 1, degree - split))
    return (op, varied(rng, depth - 1, degree), varied(rng, depth - 1, degree))


def maximal():
    # Each side has 22 nested guards, one variable and 22 alternatives.
    # Expanding the outer alternative adds two nodes without extra depth.
    p = q = "x"
    for k in range(22):
        other = k if k < 21 else ("-", 3, "x")
        p = band("!=", 2 * k, 88 - 2 * k, p, other)
        q = band("==", 2 * k + 1, 88 - 2 * k, other, q, -1)
    return ("*", p, q)


def limits(expr):
    if type(expr) is not tuple:
        return 1, 1, int(expr == "x")
    left, right = expr[-2:]
    a, b, c = limits(left)
    d, e, f = limits(right)
    return 1 + a + d, 1 + max(b, e), c + f if expr[0] == "*" else max(c, f)


def small():
    yes = ("-", ("*", 5, "x"), 14)
    no = ("-", -1, ("*", "x", "x"))
    # A small grid covers constants, both signs, linear tests and root ties.
    for relation in TESTS:
        for a in range(-2, 3):
            for b in range(-3, 4):
                for c in range(-4, 5):
                    yield 9, ("if", relation, a, b, c, yes, no)
        for a, b, c in ((1, -16, 64), (-3, 30, -72), (9, -30, 25),
                        (4, -28, 48), (24, -204, 433), (0, -10**30, 10**30),
                        (10**30, -10**30, 1), (-1, 8, -17)):
            for n in (0, 1, 4, 6, 8, 9, 18):
                yield n, ("if", relation, a, b, c, yes, no)

    for n in (0, 1, 2, 3, 8, 19, 31):
        for k in range(9):
            yield n, power(k)
        for relation in TESTS:
            first = band(relation, 2, 11, power(3), yes)
            second = band("!=", 3, 11, power(5), no, -2)
            mixed = ("*", first, second)
            yield n, mixed
            yield n, ("-", mixed, mixed)
            yield n, band("<", 1, 13, band("==", 2, 12, mixed, 0), second, -3)
            yield n, band("==", 3, 4, first, band(">=", 2, 5, -1, second))

    rng = Random(14063)
    for _ in range(250):
        yield rng.randint(0, 28), varied(rng, 5, 8)
    full = maximal()
    assert limits(full) == (95, 24, 2)
    for n in (0, 1, 16, 46, 88, 89, 95):
        yield n, full
        yield n, ("*", ("-", "x", 1), band(">=", 1, 5, -6, 4))
        yield n, ("*", band("==", 2, 5, 0, 3), 0)


def analytic(n):
    # Summing a falling factorial follows from the binomial sum identity.
    p = 1
    factorial = 1
    for k in range(1, 9):
        p = ("*", p, ("-", "x", k - 1))
        factorial *= k
        yield p, factorial * comb(n, k + 1)

    # Horner form of (x + 1)**9 - x**9, whose total telescopes.
    delta = 9
    for k in range(7, -1, -1):
        delta = ("+", ("*", delta, "x"), comb(9, k))
    yield delta, n**9

    last = n - 2
    yield band("==", last, last, ("*", -7, power(8)), 1, -1), n - 1 - 7 * last**8
    r, s = n // 3, n - 3
    yield band("!=", r, s, ("-", "x", 3), -8), n * (n - 1) // 2 - 3 * n - r - s - 10
    yield ("if", "==", 2, -2 * r - 1, r, "x", 0), r
    yield band("<=", r, s, delta, 0), (s + 1)**9 - r**9
    yield band("==", r, r + 1, ("+", "x", 1), 0), 2 * r + 3

    # The square threshold lies one unit beyond an exact square.
    mid, width = n // 2, n // 4
    count = 2 * width + 1
    interior = ("if", "<", 1, -2 * mid, mid**2 - width**2 - 1, ("*", -3, "x"), 4)
    yield interior, -3 * mid * count + 4 * (n - count)

    lower = ("if", "<=", 0, -1, r, "x", 0)
    window = band(">", n // 5, s, 5, 0, -1)
    yield ("*", lower, window), 5 * (s - r) * (r + s - 1) // 2

    factor = 10**15
    yield ("if", "<=", 0, -factor, factor * (n - 5) + 1, -11, 0), -44
    huge = 10**30
    yield ("if", "!=", huge, -huge, huge, -1000000, 7), -1000000 * n
    yield ("if", ">=", 0, 0, 0, "x", -2), n * (n - 1) // 2


if __name__ == "__main__":
    short = large = 0
    for count, tree in small():
        size, depth, degree = limits(tree)
        assert size <= 95 and depth <= 24 and degree <= 8
        check_answer(count, tree, sum(literal(tree, x) for x in range(count)))
        short += 1
    for count in (10**15 - 87, 10**15 - 1, 10**15):
        for tree, answer in analytic(count):
            size, depth, degree = limits(tree)
            assert size <= 95 and depth <= 24 and degree <= 8
            check_answer(count, tree, answer)
            large += 1
    assert short >= 370 and large >= 5
    print("Verified", short, "literal totals and", large, "analytic totals")
