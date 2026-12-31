"""Compare against direct substitution at every position in each short range."""

import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


TESTS = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
         "!=": operator.ne, ">=": operator.ge, ">": operator.gt}
BINARY = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def reference(tree, x):
    if type(tree) is int:
        return tree
    if tree == "x":
        return x
    if tree[0] == "if":
        _, op, a, b, c, yes, no = tree
        v = a * x**2 + b * x + c
        return reference(yes if TESTS[op](v, 0) else no, x)
    op, left, right = tree
    return BINARY[op](reference(left, x), reference(right, x))


def expressions():
    for leaf in (0, 1000000, -1000000, "x"):
        yield leaf
    yield ("if", "<", 0, 1, -10, ("*", 2, "x"), 25)
    limit = 10**30
    curves = ((0, 0, 0), (0, 0, -1), (0, 1, -1), (0, -1, 0),
              (1, -1, 0), (1, -2, 0), (-1, 8, -16), (1, 0, 1),
              (6, -11, 5), (-4, 8, -3), (1, -29, 210),
              (limit, -limit, -1), (-limit, limit, 1))
    cost = ("*", ("-", "x", 3), ("+", "x", 1))
    credit = ("if", "!=", 1, -1, 0, ("-", -8, "x"), -2)
    for relation in TESTS:
        for a, b, c in curves:
            yield ("if", relation, a, b, c, -3, 5)
            choice = ("if", relation, a, b, c, cost, credit)
            yield ("*", choice, ("-", ("if", "<", -a, -b, -c, "x", 4), 2))
            yield ("if", relation, a, b, c, ("*", choice, -7), "x")

    # Each child starts with seven nodes and degree four. Twenty extra
    # binary levels yield 47 nodes per child and depth 24 at the product.
    square = ("*", "x", "x")
    left = right = ("*", square, square)
    for k in range(20):
        left = ("if", "!=", 0, 1, -(k % 7), left, -k)
        right = ("-", 999999, right)
    yield ("*", left, right)


def check():
    count = 0
    for expr in expressions():
        expected = 0
        for n in range(17):
            if n:
                expected += reference(expr, n - 1)
            actual = solve(n, expr)
            assert type(actual) is int and actual == expected, (n, expr, expected, actual)
            count += 1
    assert count >= 360


if __name__ == "__main__":
    check()
