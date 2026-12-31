"""Compare totals with a separate per-index interpreter."""

import operator
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


relations = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
             "!=": operator.ne, ">=": operator.ge, ">": operator.gt}
arithmetic = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def at(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, op, a, b, c, yes, no = node
        matched = relations[op](a * x**2 + b * x + c, 0)
        return at(yes if matched else no, x)
    op, left, right = node
    return arithmetic[op](at(left, x), at(right, x))


def check(node):
    total = 0
    for n in range(17):
        if n:
            total += at(node, n - 1)
        got = solve(n, node)
        assert type(got) is int and got == total, (node, n, got, total)


def sample(rng, depth, degree):
    if not depth or rng.randrange(6) == 0:
        if degree and rng.randrange(2):
            return "x"
        return rng.randint(-100, 100)
    op = rng.choice(("+", "-", "*", "if", "if"))
    if op == "if":
        p = rng.randrange(-3, 18)
        q = rng.randrange(-3, 18)
        a = rng.choice((-3, -1, 1, 2))
        return ("if", rng.choice(tuple(relations)), a, -a * (p + q),
                a * p * q + rng.choice((0, 0, 1, -1)),
                sample(rng, depth - 1, degree), sample(rng, depth - 1, degree))
    left = right = degree
    if op == "*":
        left = rng.randrange(degree + 1)
        right = degree - left
    return op, sample(rng, depth - 1, left), sample(rng, depth - 1, right)


def balanced(leaves, start=0):
    if leaves == 1:
        return start - 12
    half = leaves // 2
    return ("if", "<", 0, 1, -start - half, balanced(half, start),
            balanced(leaves - half, start + half))


def main():
    for expr in (0, "x", -1000000, ("*", -3, 8), ("-", "x", "x"),
                 ("*", ("-", "x", "x"), ("+", "x", 9)),
                 ("if", "<", 0, 1, -10, ("*", 2, "x"), 25)):
        check(expr)

    # The shared range and repeated child expressions must remain untouched.
    shared = ("if", "<=", 0, 1, -4, -8, ("+", 0, ("*", 1, "x")))
    check(("+", ("if", ">", 1, -6, 5, "x", shared), shared))
    check(("*", ("if", "==", 0, 1, 0, "x", 0), ("+", 5, "x")))

    big = 10**30
    tests = ((0, 0, 0), (0, 0, 1), (0, 0, -1), (0, 1, -15),
             (0, -2, 7), (1, -15, 0), (1, -12, 36), (-1, 12, -36),
             (1, -5, 6), (-1, 5, -6), (4, -8, 3), (-4, 8, -3),
             (1, 4, 10), (1, -60, 899), (big, -big, 0), (-big, big, -1))
    for op in relations:
        for a, b, c in tests:
            branch = ("if", op, a, b, c, -31, 73)
            check(branch)
            check(("*", branch, ("if", "==", 1, -6, 8, "x", ("-", 7, "x"))))

    # 45 nodes on the left, 49 on the right, depth 24 and degree eight.
    deep = "x"
    for i in range(22):
        deep = ("*", deep, "x" if i < 7 else -1000000)
    check(("+", deep, balanced(25)))

    rng = Random(7109)
    for _ in range(192):
        check(sample(rng, 5, 8))


if __name__ == "__main__":
    main()
