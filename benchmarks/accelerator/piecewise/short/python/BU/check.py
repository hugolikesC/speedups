"""Compare each short length with a literal one-index interpreter."""

import sys
from operator import add, eq, ge, gt, le, lt, mul, ne, sub
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from candidate import solve


tests = {"<": lt, "<=": le, "==": eq, "!=": ne, ">=": ge, ">": gt}
arithmetic = {"+": add, "-": sub, "*": mul}


def at(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, test, a, b, c, yes, no = node
        return at(yes if tests[test](a*x*x + b*x + c, 0) else no, x)
    op, left, right = node
    return arithmetic[op](at(left, x), at(right, x))


def shape(node):
    if type(node) is not tuple:
        return 1, 1, int(node == "x")
    p, d, a = shape(node[-2])
    q, e, b = shape(node[-1])
    return 1 + p + q, 1 + max(d, e), a + b if node[0] == "*" else max(a, b)


def examples():
    yield 0
    yield -1000000
    yield "x"
    yield ("*", ("-", 0, "x"), ("+", 1, "x"))
    yield ("-", ("*", 1000000, -1000000), ("-", -9, 4))
    band = ("if", "<=", 1, -12, 27, ("-", "x", 2), -3)
    edge = ("if", "!=", 1, -15, 0, 1, -5)
    yield ("if", "==", 1, -4, 3, band, band)
    equivalent = ("if", "!=", 1, -4, 3, ("-", 8, 5), ("+", 1, 2))
    yield ("*", equivalent, ("-", 8, "x"))
    nested = ("if", "==", 1, -16, 15, ("*", "x", "x"), ("+", band, "x"))
    yield ("if", "<=", 1, -16, 15, nested, ("-", "x", 13))
    large = ("*", 1000000, "x")
    for _ in range(3):
        large = ("*", large, large)
    yield ("if", "==", 1, -30, 225, large, edge)
    for factor in (0, 1, -3, band, edge, ("-", 29, 29)):
        yield ("*", factor, band)
        yield ("*", edge, factor)
    for test in tests:
        for a, b, c in (
            (0, 0, 0), (0, 0, -1), (0, 0, 1), (0, -3, 9),
            (1, -14, 49), (-1, 15, 0), (1, -11, 30),
            (2, -8, 1), (-3, 0, -1), (10**30, -10**30, -1),
        ):
            term = ("if", test, a, b, c, ("*", band, edge), ("-", 4, band))
            yield ("+", ("*", term, ("+", "x", 1)), edge)

    tree = ("*", "x", "x")
    for i in range(22):
        side = ("if", "<=", 1, -2*i, i*i - 4, "x", -1)
        if i == 1:
            side = ("+", side, ("*", 3, "x"))
        tree = ("*" if i < 6 else "+", tree, side)
    assert shape(tree) == (95, 24, 8)
    yield tree


def main():
    checked = 0
    for expr in examples():
        nodes, depth, degree = shape(expr)
        assert nodes <= 95 and depth <= 24 and degree <= 8
        expected = 0
        for n in range(17):
            if n:
                expected += at(expr, n - 1)
            result = solve(n, expr)
            assert type(result) is int and result == expected, (n, expr, result, expected)
            checked += 1
    assert checked >= 360
    print(checked, "totals checked")


if __name__ == "__main__":
    main()
