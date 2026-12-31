"""Use a scalar oracle at every legal short length."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def at(expr, x):
    if type(expr) is int:
        return expr
    if expr == "x":
        return x
    if expr[0] == "if":
        _, test, a, b, c, yes, no = expr
        score = a * x * x + b * x + c
        matches = {"<": score < 0, "<=": score <= 0, "==": score == 0,
                   "!=": score != 0, ">=": score >= 0, ">": score > 0}
        return at(yes if matches[test] else no, x)
    op, first, second = expr
    u, v = at(first, x), at(second, x)
    if op == "+":
        return u + v
    if op == "-":
        return u - v
    return u * v


def verify(expr):
    expected = 0
    for n in range(17):
        result = solve(n, expr)
        assert type(result) is int and result == expected, (expr, n, result, expected)
        expected += at(expr, n)
    return 17


def largest():
    # The left chain has 45 nodes and depth 23. The right product has
    # 49 nodes and degree seven. Joining them reaches all three limits.
    left = "x"
    for _ in range(22):
        left = ("*", left, -999_999)
    right = ("if", "!=", 1, -15, 0, -1_000_000, 1_000_000)
    for _ in range(7):
        right = ("*", right, "x")
    for _ in range(8):
        right = ("*", right, ("*", 999_999, -1_000_000))
    return ("*", left, right)


def main():
    example = ("if", "<", 0, 1, -10, ("*", 2, "x"), 25)
    assert solve(12, example) == 140
    total = sum(verify(e) for e in (
        "x", 0, -1_000_000, ("-", 19, "x"), ("*", "x", 0), example, largest()))
    big = 10**30
    guards = (
        (0, 0, 0), (0, 0, -1), (0, 0, 1), (0, 1, -7), (0, -2, 12),
        (1, -15, 0), (1, -14, 49), (1, -5, 6), (1, -12, 20),
        (4, -24, 35), (-4, 24, -35), (1, -4, 5), (-1, 9, -8),
        (big, -big, 1), (-big, 0, big), (0, big, -big),
        (big // 64, -big // 4, big - 1),
    )
    for op in ("==", "!=", "<", "<=", ">", ">="):
        for a, b, c in guards:
            fee = ("if", op, a, b, c, -25, 10)
            total += verify(fee)
            # Mixed branches must see original indices even after filtering.
            inner = ("if", "==", 1, -12, 20, ("*", "x", -2), ("-", 5, "x"))
            units = ("if", op, a, b, c, ("+", "x", inner),
                     ("if", ">", 0, 1, -3, ("-", inner, 7), -11))
            total += verify(("*", ("-", fee, "x"), ("+", units, ("*", "x", "x"))))
    print(total, "short sums checked")


if __name__ == "__main__":
    main()
