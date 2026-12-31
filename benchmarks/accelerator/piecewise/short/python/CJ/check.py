"""Independent scalar evaluation on every short length."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def point(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, rel, a, b, c, left, right = node
        value = a * x**2 + b * x + c
        take = {"<": value < 0, "<=": value <= 0, "==": value == 0,
                "!=": value != 0, ">=": value >= 0, ">": value > 0}
        return point(left if take[rel] else right, x)
    left, right = point(node[1], x), point(node[2], x)
    if node[0] == "+":
        return left + right
    if node[0] == "-":
        return left - right
    assert node[0] == "*"
    return left * right


def balanced(op, leaves):
    if len(leaves) == 1:
        return leaves[0]
    k = len(leaves) // 2
    return op, balanced(op, leaves[:k]), balanced(op, leaves[k:])


def limits(node):
    if type(node) is not tuple:
        return 1, 1, int(node == "x")
    a, b, c = limits(node[-2])
    d, e, f = limits(node[-1])
    return a + d + 1, max(b, e) + 1, (c + f if node[0] == "*" else max(c, f))


def large():
    factors = [("-", "x", i) for i in range(7)] + [("+", 4, -2)]
    core = ("*", balanced("*", factors), balanced("+", list(range(14))))
    for i in range(16):
        core = ("-", i - 9, core)
    tree = ("*", ("if", "!=", 1, -14, 33, core, -17), "x")
    assert limits(tree) == (95, 24, 8)
    return tree


def trees():
    yield from (0, -1000000, 1000000, "x", ("-", 5, "x"), large())
    big = 10**30
    roots = ((0, 0, 0), (0, 0, -5), (0, 0, 5), (0, -1, 9), (0, 1, -15),
             (1, -15, 0), (1, -7, 12), (-1, 6, -9), (1, 0, 2),
             (4, -8, 3), (-3, 26, -7), (big, -big, 0), (1, -big, big))
    for rel in ("<", "<=", "==", "!=", ">=", ">"):
        for a, b, c in roots:
            gate = ("if", rel, a, b, c, -11, 43)
            inner = ("if", "==", 1, -9, 14, ("-", 1, "x"), ("*", 4, "x"))
            nested = ("if", rel, a, b, c, inner, ("+", "x", -6))
            yield gate
            yield ("-", ("*", -8, nested), ("*", 0, gate))
            yield ("*", ("+", gate, nested), ("-", inner, ("*", "x", nested)))
            yield ("if", rel, a, b, c, ("*", inner, inner), -59)


def check():
    count = 0
    for tree in trees():
        for n in range(17):
            expected = sum(point(tree, i) for i in range(n))
            answer = solve(n, tree)
            assert type(answer) is int and answer == expected, (n, tree, answer, expected)
            count += 1
    assert count >= 360
    assert solve(12, ("if", "<", 0, 1, -10, ("*", 2, "x"), 25)) == 140
    print(count, "scalar comparisons passed")


if __name__ == "__main__":
    check()
