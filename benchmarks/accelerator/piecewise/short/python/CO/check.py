"""Independent scalar checks for every supported horizon."""

import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


TESTS = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
         "!=": operator.ne, ">=": operator.ge, ">": operator.gt}
OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def point(expr, x):
    if type(expr) is int:
        return expr
    if expr == "x":
        return x
    if expr[0] == "if":
        _, relation, a, b, c, yes, no = expr
        hit = TESTS[relation](a * x**2 + b * x + c, 0)
        return point(yes if hit else no, x)
    op, left, right = expr
    return OPS[op](point(left, x), point(right, x))


def size(expr):
    if type(expr) is not tuple:
        return 1, 1, int(expr == "x")
    p, h, d = size(expr[-2])
    q, k, e = size(expr[-1])
    return p + q + 1, max(h, k) + 1, d + e if expr[0] == "*" else max(d, e)


def largest():
    left = "x"
    for _ in range(7):
        left = ("*", left, "x")
    for i in range(15):
        left = ("-", left, i - 1000000)
    row = ["x" if i % 2 else -i for i in range(25)]
    while len(row) > 1:
        pairs = [("+", row[i], row[i + 1]) for i in range(0, len(row) - 1, 2)]
        if len(row) % 2:
            pairs.append(row[-1])
        row = pairs
    tree = ("if", ">", 1, -8, 12, left, row[0])
    assert size(tree) == (95, 24, 8)
    return tree


def check(expr):
    nodes, depth, degree = size(expr)
    assert nodes <= 95 and depth <= 24 and degree <= 8
    expected = 0
    for n in range(17):
        if n:
            expected += point(expr, n - 1)
        answer = solve(n, expr)
        assert type(answer) is int and answer == expected, (n, expr, answer, expected)


def main():
    check(largest())
    for expr in ("x", 0, -1000000, 1000000, ("-", 7, "x"), ("-", "x", 5),
                 ("*", 0, ("+", "x", 1)), ("*", ("-", 5, 5), "x")):
        check(expr)
    limit = 10**30
    rules = ((0, 0, 0), (0, 0, -limit), (0, 0, limit), (0, 1, -15),
             (0, -3, 14), (0, -limit, limit), (1, 0, 0), (1, 0, 1),
             (1, -11, 30), (-1, 11, -30), (1, -14, 49), (-1, 15, 0),
             (4, -16, 15), (limit, -limit, -1), (-limit, limit, 1))
    for relation in TESTS:
        for a, b, c in rules:
            choice = ("if", relation, a, b, c, 17, -23)
            nested = ("if", relation, a, b, c, ("-", 9, "x"),
                      ("if", "==", 1, -8, 7, -11, ("*", "x", "x")))
            check(choice)
            check(nested)
            check(("*", ("+", choice, "x"), ("-", nested, choice)))
            check(("if", "!=", -1, 11, -28, nested, ("*", 3, choice)))
    example = ("if", "<", 0, 1, -10, ("*", 2, "x"), 25)
    assert solve(12, example) == 140


if __name__ == "__main__":
    main()
