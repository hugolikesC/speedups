"""Cross-check short conditional sums against a scalar interpreter."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def point(expr, x):
    if type(expr) is int:
        return expr
    if expr == "x":
        return x
    if expr[0] == "if":
        _, rel, a, b, c, yes, no = expr
        y = a * x**2 + b * x + c
        matches = {"<": y < 0, "<=": y <= 0, "==": y == 0,
                   "!=": y != 0, ">=": y >= 0, ">": y > 0}
        return point(yes if matches[rel] else no, x)
    op, left, right = expr
    u, v = point(left, x), point(right, x)
    if op == "-":
        return u - v
    if op == "+":
        return u + v
    return u * v


def shapes():
    for expr in (0, -1000000, "x", ("-", "x", 15), ("*", 0, "x")):
        yield expr
    relations = ("<", "<=", "==", "!=", ">=", ">")
    bound = 10**30
    for op in relations:
        gate = ("if", op, 1, -9, 18, -4, 3)  # Roots 3 and 6.
        yield ("*", gate, ("if", op, 1, -9, 18, 0, -1000000))
        for other in relations:
            second = ("if", other, -1, 10, -25, 11, -7)
            yield ("*", gate, second)
            yield ("*", ("if", op, 1, -9, 18, -5, 0), second)
            yield ("*", ("if", op, 1, -9, 18, "x", -4),
                   ("if", other, 1, -9, 18, ("-", 3, "x"), ("*", "x", "x")))
            yield ("*", gate, ("if", other, 1, -9, 18, 7, -11))
        for a, b, c in ((0, 0, 0), (0, -3, 15), (1, -5, 5),
                        (-1, 0, -1), (bound, -bound, -1), (1, -1, 0)):
            cond = ("if", op, a, b, c, ("-", "x", 6), ("*", gate, "x"))
            # The outer branch selects noncontiguous indices.
            inner = ("if", "!=", 1, -9, 18, ("*", cond, gate), 4)
            yield ("*", inner, ("if", op, a, b, c, -3, ("+", 1, "x")))

    # Each side has 7 + 2*20 nodes, depth 23 and degree 4.
    square = ("*", "x", "x")
    left = right = ("*", square, square)
    for j in range(20):
        left = ("+", left, 1000000)
        right = ("if", "!=", 1, -2*j, j*j, right, -1000000)
    yield ("*", left, right)


def main():
    checks = 0
    for expr in shapes():
        for n in range(17):
            answer = solve(n, expr)
            expected = sum(point(expr, x) for x in range(n))
            assert type(answer) is int and answer == expected, (n, expr, answer, expected)
            checks += 1
    assert checks >= 360
    print(checks, "exact sums checked")


if __name__ == "__main__":
    main()
