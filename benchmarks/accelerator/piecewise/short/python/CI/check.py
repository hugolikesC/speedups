"""Check every short length against an independent pointwise interpreter."""

import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


TESTS = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
         "!=": operator.ne, ">=": operator.ge, ">": operator.gt}
ARITH = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def direct(tree, i):
    if type(tree) is not tuple:
        return i if tree == "x" else tree
    if tree[0] == "if":
        _, op, a, b, c, yes, no = tree
        active = TESTS[op](a * i**2 + b * i + c, 0)
        return direct(yes if active else no, i)
    op, lhs, rhs = tree
    return ARITH[op](direct(lhs, i), direct(rhs, i))


def shape(tree):
    if type(tree) is not tuple:
        return 1, 1, int(tree == "x")
    size, depth, degree = shape(tree[-2])
    s, d, k = shape(tree[-1])
    return 1 + size + s, 1 + max(depth, d), degree + k if tree[0] == "*" else max(degree, k)


def deep(shift):
    branch = ("*", ("*", "x", "x"), ("*", "x", "x"))
    for i in range(5):
        root = i + shift
        branch = ("if", "!=", 1, -2 * root, root**2, branch, -i)
        branch = ("+", branch, i + 1)
        branch = ("if", "<", 0, 1, -i, -1000000, branch)
        branch = ("*", -1000000, branch)
    return branch


def trees():
    yield from (0, -1000000, 1000000, "x", ("-", 8, "x"))
    yield ("if", "<", 0, 1, -10, ("*", 2, "x"), 25)
    hard = ("*", deep(0), deep(5))
    assert shape(hard) == (95, 24, 8)
    yield hard
    big = 10**30
    k = 10**28
    a = ("+", ("*", -3, "x"), 11)
    b = ("-", ("*", "x", "x"), 5)
    test = ("if", "<=", 1, -10, 16, a, ("-", 3, b))
    for op in TESTS:
        for coeffs in ((0, 0, 0), (0, 0, -1), (0, 0, big),
                       (0, big, -big), (0, -3, 16), (1, -31, 240),
                       (1, -7, 12), (-1, 14, -49), (4, -28, 47),
                       (k, -10*k, 25*k-1), (-big, big, big)):
            guard = ("if", op, *coeffs)
            low = guard + (a, -12)
            high = guard + (-14, b)
            flat = guard + (6, -7)
            mixed = guard + (a, b)
            yield low
            yield high
            yield flat
            yield mixed
            yield ("*", guard + (a, 0), test)
            yield ("*", test, guard + (0, b))
            yield ("*", guard + (0, -7), ("if", "==", 1, -9, 18, b, 0))
            yield ("*", "x", guard + (0, 0))
            yield ("*", ("-", low, high), ("+", flat, mixed))
            yield ("*", ("if", ">=", -1, 12, -20, low, high), test)
            yield ("-", ("*", 0, mixed), ("*", test, -4))


def main():
    checks = 0
    for tree in trees():
        size, depth, degree = shape(tree)
        assert size <= 95 and depth <= 24 and degree <= 8
        expected = 0
        for n in range(17):
            if n:
                expected += direct(tree, n - 1)
            result = solve(n, tree)
            assert type(result) is int and result == expected, (tree, n, result, expected)
            checks += 1
    assert solve(12, ("if", "<", 0, 1, -10, ("*", 2, "x"), 25)) == 140
    assert checks >= 360
    print("Verified", checks, "exact totals.")


if __name__ == "__main__":
    main()
