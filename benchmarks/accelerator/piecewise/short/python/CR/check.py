"""Small exact differential checks against a literal tree interpreter."""

import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve

compare = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
           "!=": operator.ne, ">=": operator.ge, ">": operator.gt}
calculate = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def literal(tree, x):
    if type(tree) is int:
        return tree
    if type(tree) is str:
        return x
    if tree[0] == "if":
        _, test, a, b, c, yes, no = tree
        matched = compare[test](a * x**2 + b * x + c, 0)
        return literal(yes if matched else no, x)
    op, l, r = tree
    return calculate[op](literal(l, x), literal(r, x))


def shape(tree):
    if type(tree) is not tuple:
        return 1, 1, int(tree == "x")
    a, b, c = shape(tree[-2])
    d, e, f = shape(tree[-1])
    return 1 + a + d, 1 + max(b, e), c + f if tree[0] == "*" else max(c, f)


def examples():
    limit = "x"
    for _ in range(3):
        limit = ("*", limit, limit)
    for _ in range(20):
        limit = ("*", limit, ("*", -1000000, 1000000))
    assert shape(limit) == (95, 24, 8)
    yield from (0, -1000000, 1000000, "x", limit, ("*", "x", "x"),
                ("*", 0, ("-", 5, "x")), ("*", ("+", 3, "x"), -7),
                ("-", ("*", 2, "x"), ("+", "x", -5)))
    huge = 10**30
    guard = ("if", "!=", 1, -6, 9, ("-", "x", 8), 0)
    for relation in compare:
        for a, b, c in ((0, 0, 0), (0, 0, -3), (0, 1, -15), (0, -2, 0),
                        (1, -7, 12), (-1, 7, -12), (1, -6, 9),
                        (4, -8, 3), (1, 0, 1), (huge, -huge, -1),
                        (-huge, huge, 0), (1, -16, 0)):
            choice = ("if", relation, a, b, c, guard, ("+", "x", -4))
            yield choice
            yield ("*", ("-", 7, choice), ("*", guard, ("+", "x", 1)))
            yield ("+", ("*", -3, choice), ("if", relation, a, b, c, "x", -7))


def check():
    assert solve(12, ("if", "<", 0, 1, -10, ("*", 2, "x"), 25)) == 140
    count = 0
    for tree in examples():
        nodes, depth, degree = shape(tree)
        assert nodes <= 95 and depth <= 24 and degree <= 8
        for n in range(17):
            expected = sum(literal(tree, x) for x in range(n))
            got = solve(n, tree)
            assert type(got) is int and got == expected, (tree, n, got, expected)
            count += 1
    assert count >= 360
    print(count, "differential checks passed")


if __name__ == "__main__":
    check()
