"""Differential checks against direct per-position arithmetic."""

import operator
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from candidate import solve


relations = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
             "!=": operator.ne, ">=": operator.ge, ">": operator.gt}
arithmetic = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def direct(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, op, a, b, c, yes, no = node
        selected = relations[op](a * x * x + b * x + c, 0)
        return direct(yes if selected else no, x)
    op, left, right = node
    return arithmetic[op](direct(left, x), direct(right, x))


def examples():
    yield from (0, -1000000, 1000000, "x", ("*", "x", "x"))
    yield ("if", "<", 0, 1, -10, ("*", 2, "x"), 25)
    limit = 10**30
    fee = ("-", ("*", "x", "x"), 7)
    rebate = ("if", "==", 1, -3, 2, -11, ("-", 3, "x"))
    for op in relations:
        # All nine pairs of signs at x = 0 and x = 1, including cancellation.
        for start in (-1, 0, 1):
            for end in (-1, 0, 1):
                a = limit - 2
                yield ("if", op, a, end - start - a, start, fee, rebate)
                yield ("if", op, a, end - start - a, start, -1000000, 1000000)
        for a, b, c in ((0, 0, 0), (0, -1, 6), (1, -7, 12), (-1, 7, -12),
                        (1, -8, 16), (1, 0, 1), (3, -5, 1), (-limit, limit, 0)):
            choice = ("if", op, a, b, c, fee, rebate)
            yield choice
            yield ("-", ("*", choice, rebate), ("+", ("*", -9, choice), fee))
    yield ("if", "!=", 1, 0, 0, rebate, rebate)
    yield ("*", "x", fee)
    yield ("*", fee, "x")
    yield ("*", fee, -9)
    yield ("*", fee, 0)
    yield ("*", 0, fee)

    # Seven products, twelve conditional factors and four offsets.
    # 1 + 7*2 + 12*6 + 4*2 = 95 nodes, depth 24, degree 8.
    tree = "x"
    for _ in range(7):
        tree = ("*", tree, "x")
    for i in range(12):
        factor = ("if", "<=", 0, 1, -i, -3, ("*", 1000000, -1000000))
        tree = ("*", tree, factor)
    for _ in range(4):
        tree = ("+", tree, -1000000)
    yield tree


def main():
    checks = 0
    for expr in examples():
        expected = 0
        for n in range(17):
            if n:
                expected += direct(expr, n - 1)
            actual = solve(n, expr)
            assert type(actual) is int and actual == expected, (n, expr, actual, expected)
            checks += 1
    assert checks >= 360
    assert solve(12, ("if", "<", 0, 1, -10, ("*", 2, "x"), 25)) == 140
    print(checks, "differential checks passed")


if __name__ == "__main__":
    main()
