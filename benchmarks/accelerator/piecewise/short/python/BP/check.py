"""Compare against an independent scalar walk on each index."""

import operator
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


REL = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
       "!=": operator.ne, ">=": operator.ge, ">": operator.gt}
OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def point(e, x):
    if type(e) is int:
        return e
    if e == "x":
        return x
    if e[0] == "if":
        _, test, a, b, c, yes, no = e
        return point(yes if REL[test](a * x**2 + b * x + c, 0) else no, x)
    return OPS[e[0]](point(e[1], x), point(e[2], x))


def size(e):
    if type(e) is not tuple:
        return 1, 1, int(e == "x")
    l, h, a = size(e[-2])
    r, j, b = size(e[-1])
    return l + r + 1, max(h, j) + 1, a + b if e[0] == "*" else max(a, b)


def limit_tree():
    e = ("*", "x", "x")
    for i in range(2, 8):
        e = ("*", e, ("+", "x", -i))
    for i in range(8, 22):
        e = ("if", "!=", 0, 1, -i, e, ("*", -i, "x"))
    for i in (22, 23):
        e = ("+", e, ("if", ">", 1, -4, -i, ("*", 10**6, "x"), -10**6))
    assert size(e) == (95, 24, 8)
    return e


def trees():
    yield from (0, -10**6, 10**6, "x", ("*", "x", "x"), limit_tree())
    trend = ("-", "x", 4)
    part = ("if", "<", -1, 10, -21, ("*", -3, "x"), ("+", 5, "x"))
    yield ("*", 0, part)
    yield ("*", part, 0)
    yield ("-", part, part)
    yield ("*", ("-", "x", "x"), part)
    yield ("*", ("*", trend, part), ("*", part, trend))
    yield ("*", ("*", 7, 0), ("+", 0, part))
    big = 10**30
    for abc in ((1, -5, 6), (1, -8, 16), (-1, 14, -33), (1, 0, 1),
                (4, -8, 3), (0, 1, -7), (0, -1, 7), (0, 0, 0),
                (0, 0, -big), (0, 0, big), (big, -big, 0), (-big, big, 1)):
        for test in REL:
            gate = ("if", test, *abc, trend, 0)
            other = ("if", test, *abc, 0, -3)
            price = ("if", test, *abc, part, -7)
            yield gate
            yield other
            yield ("if", test, *abc, -10**6, 10**6)
            yield ("if", test, *abc, part, part)
            yield ("*", ("*", "x", price), "x")
            yield ("*", part, gate)
            yield ("*", other, part)
            yield ("*", ("*", gate, price), ("-", 3, other))
            yield ("*", price, price)
            yield ("*", ("*", trend, price), ("+", other, ("*", -2, part)))
            yield ("if", test, *abc, ("-", 0, price), ("*", 5, part))


def check():
    count = 0
    for e in trees():
        nodes, depth, degree = size(e)
        assert nodes <= 95 and depth <= 24 and degree <= 8
        expected = 0
        for n in range(17):
            if n:
                expected += point(e, n - 1)
            result = solve(n, e)
            assert type(result) is int and result == expected, (n, e, result, expected)
            count += 1
    assert count >= 360
    assert solve(12, ("if", "<", 0, 1, -10, ("*", 2, "x"), 25)) == 140
    print(count, "tree and length pairs passed")


if __name__ == "__main__":
    check()
