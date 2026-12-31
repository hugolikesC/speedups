"""Direct scalar checks across short lengths, branch shapes and degree limits."""

import operator
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from candidate import solve


TESTS = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
         "!=": operator.ne, ">=": operator.ge, ">": operator.gt}
BINARY = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def direct(expr, x):
    if type(expr) is int:
        return expr
    if expr == "x":
        return x
    if expr[0] == "if":
        _, test, a, b, c, yes, no = expr
        take = TESTS[test](a * x * x + b * x + c, 0)
        return direct(yes if take else no, x)
    op, left, right = expr
    return BINARY[op](direct(left, x), direct(right, x))


def shape(expr):
    if type(expr) is not tuple:
        return 1, 1, int(expr == "x")
    a, b, c = shape(expr[-2])
    d, e, f = shape(expr[-1])
    return a + d + 1, 1 + max(b, e), c + f if expr[0] == "*" else max(c, f)


def large_tree():
    fourth = ("*", ("*", "x", "x"), ("*", "x", "x"))
    left = ("*", "x", ("*", "x", ("*", "x", "x")))
    for _ in range(19):
        left = ("*", left, -1000000)
    factor = ("if", "==", 1, -7, 12, -1000000, 1000000)
    for _ in range(10):
        factor = ("*", 1000000, factor)
    for i in range(9):
        fourth = ("-", fourth, i)
    return ("*", left, ("*", factor, fourth))


def examples(n):
    k = n // 2
    big = 10**30
    square = ("*", ("-", "x", 4), ("-", 7, "x"))
    shift = ("if", "!=", 0, 2, -2 * k, ("-", 1, "x"), -13)
    fourth = ("*", square, square)
    yield from (0, -1000000, "x", square, ("-", 4, square),
                ("*", 9, square), ("*", square, -10), ("*", fourth, fourth),
                ("*", square, "x"), ("*", "x", square),
                ("if", "<", 1, -12, 11, -777, 4),
                ("if", "==", 1, -9, 14, -5, ("if", ">=", 0, 1, -3, 8, -7)),
                ("if", "!=", 1, -9, 14, ("-", 5, "x"), 77),
                ("*", ("-", "x", "x"), shift), ("-", shift, ("+", shift, 7)),
                ("if", "<", 0, 1, -10, ("*", 2, "x"), 25))
    for test in TESTS:
        for a, b, c in (
            (0, 0, 0), (0, 0, big), (0, 0, -big), (0, 1, -k), (0, -1, k),
            (0, 2, 1 - 2*k), (1, -2*k, k*k), (-1, 2*k, -k*k),
            (1, 1 - n, 0), (1, -2*k - 1, k*(k + 1)), (4, -16, 15),
            (-4, 16, -15), (1, -9, 14), (-1, 7, -12), (big, -big, 1),
            (-big, big, -1), (1, big, -big), (-1, -big, big),
        ):
            branch = ("if", test, a, b, c, square, ("-", "x", 8))
            yield branch
            yield ("*", ("+", branch, 2), ("-", shift, square))


def main():
    limit = large_tree()
    assert shape(limit) == (95, 24, 8)
    count = 0
    for n in range(17):
        for expr in (*examples(n), limit):
            expected = sum(direct(expr, x) for x in range(n))
            result = solve(n, expr)
            assert type(result) is int and result == expected, (n, expr, expected, result)
            count += 1
    assert count >= 360
    print(count, "exact comparisons passed")


if __name__ == "__main__":
    main()
