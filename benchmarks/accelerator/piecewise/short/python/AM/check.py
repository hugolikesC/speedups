"""Small differential checks against literal pointwise arithmetic."""

from pathlib import Path
import operator
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


COMPARE = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
           "!=": operator.ne, ">=": operator.ge, ">": operator.gt}
ARITHMETIC = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def direct(node, x):
    if node == "x":
        return x
    if type(node) is int:
        return node
    if node[0] == "if":
        _, op, a, b, c, yes, no = node
        match = COMPARE[op](a * x * x + b * x + c, 0)
        return direct(yes if match else no, x)
    op, left, right = node
    return ARITHMETIC[op](direct(left, x), direct(right, x))


def trees():
    yield -1000000
    yield "x"
    yield ("if", "<", 0, 1, -10, ("*", 2, "x"), 25)
    big = 10**30
    factors = ((0, 0, 0), (0, 0, -1), (0, -2, 12), (1, -13, 42),
               (1, -14, 49), (1, -15, 0), (-1, 9, -14), (1, -5, 1),
               (4, -4, 1), (1, 2, 4), (big, -big, 0), (-big, big, -big))
    inner = ("if", "!=", 1, -12, 27, ("-", 4, "x"), -11)
    yield ("if", "==", 1, -1, 0, inner, inner)
    for op in COMPARE:
        for a, b, c in factors:
            yield ("if", op, a, b, c, -3, 29)
            chosen = ("if", op, a, b, c, ("*", inner, -5), ("-", "x", 7))
            yield chosen
            yield ("-", ("*", chosen, ("*", "x", inner)), ("*", 0, chosen))

    # 15 nodes for x to the eighth, 12 groups of 6 and 4 pairs.
    deep = "x"
    for _ in range(7):
        deep = ("*", deep, "x")
    for k in range(12):
        side = ("-", ("*", -1000000, 1000000), k)
        deep = ("if", "!=", 1, -2 * k, k * k, deep, side)
    for _ in range(4):
        deep = ("+", deep, -1)
    yield deep


def check():
    checks = 0
    for tree in trees():
        for n in range(17):
            want = sum(direct(tree, x) for x in range(n))
            got = solve(n, tree)
            assert type(got) is int and got == want, (n, tree, got, want)
            checks += 1
    assert checks == 3757


if __name__ == "__main__":
    check()
