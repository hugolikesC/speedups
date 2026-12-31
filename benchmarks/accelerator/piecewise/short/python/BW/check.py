"""Independent evaluation of the original predicates at each integer."""

import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def direct(expr, x):
    if type(expr) is int:
        return expr
    if expr == "x":
        return x
    if expr[0] == "if":
        _, op, a, b, c, yes, no = expr
        value = a * x**2 + b * x + c
        return direct(yes if comparisons[op](value, 0) else no, x)
    return arithmetic[expr[0]](direct(expr[1], x), direct(expr[2], x))


comparisons = {
    "<": operator.lt, "<=": operator.le, "==": operator.eq,
    "!=": operator.ne, ">=": operator.ge, ">": operator.gt,
}
arithmetic = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def check(expr):
    expected = 0
    for n in range(17):
        got = solve(n, expr)
        assert type(got) is int and got == expected, (n, expr, got, expected)
        if n < 16:
            expected += direct(expr, n)


def main():
    for expr in (0, -1000000, 1000000, "x", ("*", 0, "x"), ("-", 4, "x")):
        check(expr)

    big = 10**30
    curves = (
        (0, 0, 0), (0, 0, -3), (0, 0, 1), (0, 1, -15), (0, -2, 7),
        (0, 4, -28), (0, -4, 28), (1, -15, 0), (-1, 15, 0),
        (1, 0, 0), (-3, -1, 80), (1, -8, 12), (-1, 8, -12),
        (1, -14, 49), (-1, 14, -49), (1, -9, 20), (-1, 9, -20),
        (4, -36, 81), (4, -36, 80), (16, -88, 120), (1, -8, 17),
        (big, -big, 0), (-big, big, big), (1, -big, big - 1),
    )
    left = ("+", ("*", "x", "x"), -17)
    right = ("-", 12, ("*", 3, "x"))
    for op in comparisons:
        for a, b, c in curves:
            rate = ("if", op, a, b, c, left, right)
            check(rate)
            # Force both a shifted interval and an ordered stream of factors.
            band = ("if", "<=", 1, -13, 30, rate, -4)
            check(("*", ("-", band, "x"), ("+", rate, ("*", 2, band))))
            check(("+", ("*", -7, band), ("*", rate, -3)))

    # Eight leaves and seven products, plus twenty four-node extensions.
    # The resulting tree has 95 nodes, depth 24 and degree eight.
    tree = "x"
    for _ in range(3):
        tree = ("*", tree, tree)
    for i in range(20):
        tree = ("+", tree, ("if", "==", 1, -2 * i, i * i, -1, "x"))
    check(tree)


if __name__ == "__main__":
    main()
