"""Compare every short length with a pointwise interpreter."""

import operator
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from candidate import solve


REL = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
       "!=": operator.ne, ">=": operator.ge, ">": operator.gt}
OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def at(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, test, a, b, c, yes, no = node
        return at(yes if REL[test](a * x**2 + b * x + c, 0) else no, x)
    return OPS[node[0]](at(node[1], x), at(node[2], x))


def near_limit():
    def product(items):
        if len(items) == 1:
            return items[0]
        k = len(items) // 2
        return "*", product(items[:k]), product(items[k:])

    # Thirty leaves give 59 nodes and depth six. Each added branch
    # contributes two nodes and one level, reaching 95 nodes and depth 24.
    node = product(["x"] * 8 + [-999983, 1000000] * 11)
    for i in range(18):
        node = ("if", "!=", 1, -4*i, 4*i*i, node, -i)
    return node


def examples():
    yield 0
    yield -1000000
    yield "x"
    yield near_limit()
    yield ("if", "<", 0, 1, -10, ("*", 2, "x"), 25)
    big = 10**30
    cases = ((0, 0, 0), (0, 0, -1), (0, 0, 1), (0, 3, -7), (0, -2, 30),
             (1, -15, 0), (1, -16, 0), (1, -12, 36), (-1, 9, -20), (-1, -1, -1),
             (2, -14, 23), (6, -6, 1), (1, 0, -2), (big, -big, 0),
             (-big, big, -1), (1, -big, big - 1), (1, -big, big),
             (0, -big, big), (big, 0, -big), (1, 0, -big))
    ramp = ("-", ("*", 3, "x"), 14)
    band = ("if", "<=", 1, -13, 30, -4, 7)
    for test in REL:
        for a, b, c in cases:
            flat = ("if", test, a, b, c, 17, -23)
            mixed = ("if", test, a, b, c, ramp, ("*", band, "x"))
            yield flat
            yield mixed
            yield ("+", ("*", flat, -5), ("-", 19, mixed))
            yield ("*", ("+", mixed, flat), ("*", band, ("-", "x", -6)))
            yield ("if", ">=", 1, -14, 40, ("-", flat, band), mixed)


def check():
    count = 0
    for tree in examples():
        direct = 0
        for n in range(17):
            if n:
                direct += at(tree, n - 1)
            result = solve(n, tree)
            assert type(result) is int and result == direct, (n, tree, result, direct)
            count += 1
    assert count >= 360
    print("Verified", count, "short totals")


if __name__ == "__main__":
    check()
