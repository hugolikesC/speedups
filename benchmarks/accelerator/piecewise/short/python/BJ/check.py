"""Compare the short-range solver with literal, index-by-index evaluation."""

import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul}
TESTS = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
         "!=": operator.ne, ">=": operator.ge, ">": operator.gt}


def at(t, x):
    if t == "x":
        return x
    if type(t) is int:
        return t
    if t[0] == "if":
        _, op, a, b, c, left, right = t
        ok = TESTS[op](a * x**2 + b * x + c, 0)
        return at(left if ok else right, x)
    return OPS[t[0]](at(t[1], x), at(t[2], x))


def shape(t):
    if type(t) is not tuple:
        assert t == "x" or (type(t) is int and abs(t) <= 10**6)
        return 1, 1, int(t == "x")
    if t[0] == "if":
        assert len(t) == 7 and t[1] in TESTS
        assert all(type(v) is int and abs(v) <= 10**30 for v in t[2:5])
    else:
        assert len(t) == 3 and t[0] in OPS
    a, b, c = shape(t[-2])
    d, e, f = shape(t[-1])
    return 1 + a + d, 1 + max(b, e), c + f if t[0] == "*" else max(c, f)


def deep(sign):
    t = "x"
    for _ in range(3):
        t = ("*", t, "x")
    for j in range(18):
        t = ("+", t, sign * (j - 9))
    return ("if", "<=", sign, -10 * sign, 9 * sign, t, ("-", sign, "x"))


def examples():
    limit = ("*", deep(1), deep(-1))
    assert shape(limit) == (95, 24, 8)
    yield limit
    yield from (0, -1000000, 1000000, "x", ("*", 0, limit[1]),
                ("*", -120, -18), ("*", "x", -8), ("*", "x", "x"))
    nested = ("if", ">", -1, 10, -16, ("-", "x", 4), ("*", -11, "x"))
    shared = ("if", "==", 1, -4, 4, nested, nested)
    yield shared
    yield ("*", shared, ("*", -3, ("*", "x", "x")))
    yield ("*", ("*", -2, 4), ("+", 7, nested))
    yield ("*", 0, ("-", "x", nested))
    yield ("*", 13, ("+", "x", nested))
    bound = 10**30
    for op in TESTS:
        for a, b, c in ((0, 0, 0), (0, 0, -1), (0, 0, bound), (0, -1, 5), (1, -7, 12),
                        (-1, 14, -49), (4, -12, 9), (5, -20, 19),
                        (1, 1, 2), (-bound, bound, bound), (1, -15, 0)):
            rate = ("if", op, a, b, c, -13, 7)
            choice = ("if", op, a, b, c, nested, ("+", "x", 3))
            yield ("*", -5, rate)
            yield ("*", choice, 4)
            yield ("-", rate, choice)
            yield ("*", ("+", nested, rate), ("-", choice, ("*", 0, "x")))
            yield ("if", "!=", 1, -7, 10, ("*", "x", choice), -2)


def main():
    checked = 0
    for t in examples():
        nodes, depth, degree = shape(t)
        assert nodes <= 95 and depth <= 24 and degree <= 8
        for n in range(17):
            expected = sum(at(t, i) for i in range(n))
            got = solve(n, t)
            assert type(got) is int and got == expected, (n, t, expected, got)
            checked += 1
    assert checked >= 360
    assert solve(12, ("if", "<", 0, 1, -10, ("*", 2, "x"), 25)) == 140
    print("OK", checked, "direct comparisons and the worked example")


if __name__ == "__main__":
    main()
