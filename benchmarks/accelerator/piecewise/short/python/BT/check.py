"""Small independent comparisons with pointwise evaluation."""

import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve

REL = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
       "!=": operator.ne, ">=": operator.ge, ">": operator.gt}
OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def point(tree, x):
    if type(tree) is int:
        return tree
    if tree == "x":
        return x
    if tree[0] == "if":
        _, rel, a, b, c, yes, no = tree
        test = REL[rel](a * x ** 2 + b * x + c, 0)
        return point(yes if test else no, x)
    op, left, right = tree
    return OPS[op](point(left, x), point(right, x))


def near_limit():
    # Eight linear factors produce 31 nodes in five levels.
    layer = [("-", "x", k) for k in range(1, 9)]
    while len(layer) > 1:
        layer = [("*", a, b) for a, b in zip(layer[::2], layer[1::2])]
    root = layer[0]
    for i in range(19):
        side = ("*", -1_000_000, "x") if i < 13 else i
        root = ("-", root, side)
    return root  # 95 nodes, 24 levels, degree eight


def aligned_limit():
    # Force a full-depth chain of operations below a product. Each pair
    # of adjacent integer roots selects two exceptional positions.
    root = ("if", "<=", 1, -15, 44, ("-", 2, "x"), ("-", "x", 9))
    for i in range(20):
        k = i % 15
        side = ("if", "!=", 1, -2 * k - 1, k * (k + 1), "x", -1_000_000)
        root = ("*" if i < 6 else "-", root, side)
    factor = ("+", ("*", "x", -3), ("if", "<=", 1, -5, 4, "x", 7))
    return ("*", root, factor)  # 95 nodes, 24 levels, degree eight


def examples():
    yield aligned_limit()
    yield from (0, -1_000_000, "x", near_limit(), ("*", 0, ("-", 2, "x")))
    yield ("*", ("*", -1_000_000, -1_000_000), ("-", 3, -1_000_000))
    yield ("-", ("*", -7, ("+", "x", -2)), ("*", ("-", 8, "x"), 9))
    yield ("*", ("-", "x", ("*", 0, "x")), ("+", 0, ("*", "x", 0)))
    m = 10 ** 30
    polynomials = ((0, 0, 0), (0, 0, -m), (0, -1, 15), (0, 1, 0),
                   (1, -7, 12), (1, -12, 36), (-1, 14, -33), (4, -16, 15),
                   (1, 1, 1), (m, -m, -1))
    for rel in REL:
        for a, b, c in polynomials:
            # Evaluate the same predicate in scalar and aligned contexts.
            rate = ("if", rel, a, b, c, -5, 8)
            yield rate
            inner = ("if", "!=", 1, -9, 14, ("*", "x", "x"), 41)
            choice = ("if", rel, a, b, c, ("-", -3, inner), ("+", "x", -4))
            yield choice
            yield ("*", ("-", rate, "x"), ("*", choice, ("+", 3, inner)))
            yield ("*", ("if", rel, a, b, c, -9, choice),
                   ("if", "==", 1, -14, 45, "x", ("-", "x", 100)))


def main():
    assert solve(12, ("if", "<", 0, 1, -10, ("*", 2, "x"), 25)) == 140
    cases = 0
    for tree in examples():
        expected = 0
        for n in range(17):
            if n:
                expected += point(tree, n - 1)
            actual = solve(n, tree)
            assert type(actual) is int and actual == expected, (n, tree, actual, expected)
            cases += 1
    assert cases >= 360
    print(cases, "prefix comparisons passed")


if __name__ == "__main__":
    main()
