"""Compare the batch interpreter with an independent scalar traversal."""

import operator
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


TEST = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
        "!=": operator.ne, ">=": operator.ge, ">": operator.gt}
ARITH = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def reference(node, x):
    if node == "x":
        return x
    if type(node) is int:
        return node
    if node[0] == "if":
        _, op, a, b, c, yes, no = node
        chosen = TEST[op](a * x**2 + b * x + c, 0)
        return reference(yes if chosen else no, x)
    op, left, right = node
    return ARITH[op](reference(left, x), reference(right, x))


def dimensions(node):
    if type(node) is not tuple:
        return 1, 1, int(node == "x")
    l, h, a = dimensions(node[-2])
    r, k, b = dimensions(node[-1])
    return 1 + l + r, 1 + max(h, k), a + b if node[0] == "*" else max(a, b)


def arm(scale):
    node = ("*", ("*", "x", "x"), ("*", "x", "x"))
    for i in range(20):
        if i % 4 == 0:
            node = ("if", ">=", 1, -2 * i, i * i, node, -99)
        else:
            node = ("*", scale, node)
    return node


def examples():
    yield from (0, -1000000, 1000000, "x", ("*", "x", "x"))
    large = ("*", arm(-1000000), arm(1000000))
    assert dimensions(large) == (95, 24, 8)
    yield large
    yield ("+", arm(-1000000), arm(1000000))
    bound = 10**30
    polynomials = (
        (0, 0, 0), (0, 0, -3), (0, 0, 7), (0, 4, -20), (0, -3, 11),
        (1, 0, 0), (1, -9, 20), (-1, 15, 0), (1, -14, 49),
        (4, -16, 15), (1, -4, 6), (-2, 3, 2), (2, -3, -2),
        (bound, -bound, 1), (-bound, bound, -1),
    )
    for op in TEST:
        for a, b, c in polynomials:
            rule = ("if", op, a, b, c)
            fee = (*rule, -17, 9)
            tier = (*rule, ("-", "x", 7), ("*", -11, "x"))
            band = ("if", "<=", 1, -12, 27, tier, ("-", 5, "x"))
            yield fee
            yield tier
            yield band
            yield ("*", ("+", tier, 2), ("-", band, fee))
            yield ("-", ("*", 0, band), ("*", fee, -7))
            yield ("*", ("*", fee, "x"), ("+", ("*", 2, "x"), ("-", tier, 9)))


def main():
    assert solve(12, ("if", "<", 0, 1, -10, ("*", 2, "x"), 25)) == 140
    count = 0
    for expr in examples():
        nodes, depth, degree = dimensions(expr)
        assert nodes <= 95 and depth <= 24 and degree <= 8
        expected = 0
        for n in range(17):
            if n:
                expected += reference(expr, n - 1)
            actual = solve(n, expr)
            assert type(actual) is int and actual == expected, (n, expr, expected, actual)
            count += 1
    assert count >= 360
    print("Verified", count, "totals over lengths zero through sixteen")


if __name__ == "__main__":
    main()
