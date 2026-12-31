"""Compare short totals with a pointwise interpreter."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def point(tree, x):
    if type(tree) is int:
        return tree
    if type(tree) is str:
        return x
    if tree[0] == "if":
        _, op, a, b, c, left, right = tree
        v = a * x * x + b * x + c
        tests = {"<": v < 0, "<=": v <= 0, "==": v == 0, "!=": v != 0,
                 ">=": v >= 0, ">": v > 0}
        return point(left if tests[op] else right, x)
    p = point(tree[1], x)
    q = point(tree[2], x)
    if tree[0] == "+":
        return p + q
    if tree[0] == "-":
        return p - q
    return p * q


def dimensions(tree):
    if type(tree) is not tuple:
        return 1, 1, int(tree == "x")
    n, h, d = dimensions(tree[-2])
    m, k, e = dimensions(tree[-1])
    return n + m + 1, 1 + max(h, k), d + e if tree[0] == "*" else max(d, e)


def examples():
    yield -1000000
    yield "x"
    yield ("*", "x", "x")
    yield ("if", "<", 0, 1, -10, ("*", 2, "x"), 25)
    yield ("*", ("-", 0, 1), ("+", 4, ("*", -5, 9)))
    yield ("*", ("-", 17, 17), ("*", "x", ("-", "x", 3)))
    yield ("*", ("-", "x", 6), ("-", 9, 9))
    yield ("*", ("+", 5, "x"), ("*", 1, ("-", 7, "x")))
    yield ("*", ("-", "x", 4), ("+", 5, 9))
    yield ("*", ("*", "x", ("-", 15, 14)), ("-", "x", 1))
    yield ("if", "!=", 0, 2, -10, -3, ("+", 1, "x"))
    yield ("if", "<=", 1, 0, -4, "x", "x")
    tests = ("<", "<=", "==", "!=", ">=", ">")
    big = 10**30
    quadratics = (
        (0, 0, 0), (0, 0, -1), (0, 0, big), (0, -3, 9), (0, 9, -17),
        (1, -1, 0), (1, -7, 12), (1, -8, 16), (1, -8, 17), (-1, 9, -18),
        (16, -16, 3), (1, -29, 210), (-big, big, 0), (big, 0, -big),
    )
    for i, op in enumerate(tests):
        auxiliary = ("if", tests[i - 1], -1, 12, -20, ("-", 7, "x"), -3)
        for a, b, c in quadratics:
            flat = ("if", op, a, b, c, -11, 5)
            nested = ("if", op, a, b, c, auxiliary, ("+", "x", 1))
            yield flat
            yield ("-", nested, ("*", flat, ("*", -2, "x")))
            yield ("*", ("+", nested, flat), ("-", auxiliary, ("*", "x", "x")))

    tree = ("-", "x", 7)
    for _ in range(3):
        tree = ("*", tree, tree)
    for i in range(13):
        tree = ("*", tree, ("if", tests[i % 6], 1, -2 * i, i * i, -3, 2))
    for i in range(6):
        tree = ("*", 1000000 if i % 2 else -1000000, tree)
    assert dimensions(tree) == (95, 24, 8)
    yield tree


def main():
    checks = 0
    for expr in examples():
        nodes, depth, degree = dimensions(expr)
        assert nodes <= 95 and depth <= 24 and degree <= 8
        expected = 0
        for n in range(17):
            if n:
                expected += point(expr, n - 1)
            actual = solve(n, expr)
            assert type(actual) is int and actual == expected, (n, expr, expected, actual)
            checks += 1
    assert checks >= 360
    assert solve(12, ("if", "<", 0, 1, -10, ("*", 2, "x"), 25)) == 140


if __name__ == "__main__":
    main()
