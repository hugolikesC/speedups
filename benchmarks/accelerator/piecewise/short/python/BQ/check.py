"""Check the short interpreter against direct substitution at every index."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def _at(t, x):
    if type(t) is int:
        return t
    if t == "x":
        return x
    if t[0] == "if":
        _, op, a, b, c, yes, no = t
        v = a * x * x + b * x + c
        if v < 0:
            matched = op in ("<", "<=", "!=")
        elif v > 0:
            matched = op in (">", ">=", "!=")
        else:
            matched = op in ("<=", "==", ">=")
        return _at(yes if matched else no, x)
    left, right = _at(t[1], x), _at(t[2], x)
    if t[0] == "+":
        return left + right
    if t[0] == "-":
        return left - right
    assert t[0] == "*"
    return left * right


def _shape(t):
    if type(t) is not tuple:
        return 1, 1, int(t == "x")
    n, d, p = _shape(t[-2])
    m, h, q = _shape(t[-1])
    return n + m + 1, max(d, h) + 1, p + q if t[0] == "*" else max(p, q)


def _trees():
    yield from (0, -1_000_000, "x", ("-", 7, "x"), ("-", "x", 7), ("*", "x", "x"))
    big = 10**30
    rules = ((0, 0, 0), (0, 0, -big), (0, 1, -10), (0, -big, big),
             (1, -6, 9), (-1, 6, -9), (1, -9, 20), (1, -30, 225),
             (2, -6, 3), (1, 0, 1), (-1, 15, 0), (big, -big, 0))
    inside = ("if", ">=", -1, 14, -40, ("-", "x", 7), -4)
    yield ("if", "<", 1, -6, 5, 13, ("*", "x", inside))
    yield ("if", "==", 1, -9, 20, ("-", 11, 4), ("+", 3, -8))
    yield ("-", ("*", inside, -2), ("if", "<", 0, -1, 3, "x", 7))
    for op in ("<", "<=", "==", "!=", ">=", ">"):
        for a, b, c in rules:
            t = ("if", op, a, b, c, -9, 6)
            yield t
            yield ("if", op, a, b, c, ("*", 2, "x"), 25)
            gate = ("if", op, a, b, c, ("-", 8, "x"), inside)
            yield ("*", ("-", gate, 13), ("+", t, ("*", inside, "x")))
    yield ("*", ("-", 7, 7), inside)
    yield ("*", inside, ("+", 3, -3))
    tree = "x"
    for _ in range(7):
        tree = ("*", tree, "x")
    for i in range(8):
        tree = ("*", tree, ("if", "!=", 1, -2 * i, i * i, -1_000_000, 1_000_000))
    for i in range(8):
        tree = ("+", tree, ("if", "<=", 0, 1, -i, ("*", -1_000_000, "x"), -1_000_000))
    assert _shape(tree) == (95, 24, 8)
    yield tree


def main():
    cases = 0
    for expr in _trees():
        expected = 0
        for n in range(17):
            if n:
                expected += _at(expr, n - 1)
            got = solve(n, expr)
            assert type(got) is int and got == expected, (n, expr, got, expected)
            cases += 1
    assert cases >= 360
    print("OK", cases)


if __name__ == "__main__":
    main()
