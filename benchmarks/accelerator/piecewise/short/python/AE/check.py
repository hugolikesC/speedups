"""Compare every short prefix with independent scalar evaluation."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def at(expr, x):
    if type(expr) is int:
        return expr
    if expr == "x":
        return x
    op = expr[0]
    if op == "if":
        _, relation, a, b, c, yes, no = expr
        q = a*x*x + b*x + c
        chosen = {"<": q < 0, "<=": q <= 0, "==": q == 0,
                  "!=": q != 0, ">=": q >= 0, ">": q > 0}[relation]
        return at(yes if chosen else no, x)
    left, right = at(expr[1], x), at(expr[2], x)
    if op == "*":
        return left * right
    if op == "-":
        return left - right
    assert op == "+"
    return left + right


def check(expr):
    total = 0
    for n in range(17):
        if n:
            total += at(expr, n - 1)
        result = solve(n, expr)
        assert type(result) is int and result == total, (n, expr, result, total)
    return 17


def main():
    cap = 10**30
    k = cap // 16
    polynomials = (
        (0, 0, 0), (0, 0, -5), (0, 0, cap), (0, 1, -15), (0, -2, 7),
        (1, -7, 12), (-1, 7, -12), (1, -12, 36), (1, 0, 1),
        (1, -31, 240), (1, -30, 225), (-1, -3, -7), (1, -7, 11),
        (cap, -cap, -1), (k, -8*k, 16*k - 1), (-k, 8*k, -16*k + 1),
    )
    changes = ("*", ("-", "x", 4), ("+", "x", -7))
    count = sum(check(e) for e in (0, -1000000, "x", changes, ("-", 8, changes)))
    for op in ("<", "<=", "==", "!=", ">=", ">"):
        for a, b, c in polynomials:
            tier = ("if", op, a, b, c, -1000000, 1000000)
            discount = ("if", "!=", 1, -18, 81, ("-", 7, "x"), ("*", -1, tier))
            inner = ("if", op, a, b, c, changes, discount)
            product = ("*", tier, ("-", inner, ("+", "x", tier)))
            before = ("if", op, a, b, c, 11, changes)
            after = ("if", op, a, b, c, "x", ("-", 0, 17))
            for expr in (tier, inner, product, before, after, ("+", ("*", -5, inner), tier)):
                count += check(expr)

    # Eight factors of x give 15 nodes and depth four. Each outer
    # conditional adds four nodes and a level, reaching 95 and 24.
    large = "x"
    for _ in range(3):
        large = ("*", large, large)
    for i in range(20):
        r = i % 8
        large = ("if", "!=", 1, -2*r, r*r, large, ("-", "x", 1000000))
    count += check(large)
    assert solve(16, large) == sum(i - 1000000 if i < 8 else i**8 for i in range(16))
    assert solve(12, ("if", "<", 0, 1, -10, ("*", 2, "x"), 25)) == 140
    print(count, "prefix comparisons passed")


if __name__ == "__main__":
    main()
