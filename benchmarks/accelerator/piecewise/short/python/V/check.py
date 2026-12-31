"""Differential checks against scalar interpretation."""

import operator
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def at(tree, x):
    if type(tree) is int:
        return tree
    if tree == "x":
        return x
    if tree[0] == "if":
        _, test, a, b, c, yes, no = tree
        value = a * x**2 + b * x + c
        compare = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
                   "!=": operator.ne, ">=": operator.ge, ">": operator.gt}
        return at(yes if compare[test](value, 0) else no, x)
    left, right = at(tree[1], x), at(tree[2], x)
    if tree[0] == "+":
        return left + right
    if tree[0] == "-":
        return left - right
    return left * right


def examples():
    yield from (0, -1_000_000, "x", ("*", "x", -9), ("*", 0, "x"))
    yield ("if", "<", 0, 1, -10, ("*", 2, "x"), 25)
    left = ("if", "==", 1, -8, 7, 4, ("-", 12, "x"))
    right = ("if", "<=", 1, -9, 14, "x", -8)
    yield ("*", left, right)
    yield ("if", "!=", 0, 1, -5, -1, ("*", left, right))
    high = 10**30
    square = ("*", "x", "x")
    tests = ("<", "<=", "==", "!=", ">=", ">")
    for test in tests:
        for a, b, c in (
            (0, 0, 0), (0, 0, -1), (0, 1, -7), (0, -2, 5),
            (1, -15, 0), (1, -9, 20), (-1, 10, -25), (1, -12, 34),
            (1, 1, 9), (high, -high, 0), (-high, high, 1),
        ):
            fees = ("if", test, a, b, c, -23, 11)
            rate = ("if", ">", -1, 14, -24, ("-", 4, "x"), square)
            varied = ("if", test, a, b, c, rate, ("+", "x", fees))
            yield fees
            yield varied
            yield ("*", ("-", varied, 4), ("*", fees, rate))

    # 31 nodes of depth five, then 13 extensions by four and six by two.
    p = "x"
    for _ in range(3):
        p = ("*", p, p)
    tree = ("+", p, p)
    for i in range(13):
        tree = ("-", tree, ("if", tests[i % 6], 0, 1, -i, -1_000_000, 1_000_000))
    for _ in range(6):
        tree = ("*", tree, -1_000_000)
    yield tree  # 95 nodes, depth 24, degree eight


def check():
    cases = 0
    for tree in examples():
        expected = 0
        for n in range(17):
            if n:
                expected += at(tree, n - 1)
            answer = solve(n, tree)
            assert type(answer) is int and answer == expected, (n, tree, answer, expected)
            cases += 1
    assert cases >= 360
    print(cases, "checks passed")


if __name__ == "__main__":
    check()
