"""Independent pointwise comparisons for the short-domain solver."""

from operator import add, sub, mul, lt, le, eq, ne, ge, gt
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


TESTS = {"<": lt, "<=": le, "==": eq, "!=": ne, ">=": ge, ">": gt}
OPS = {"+": add, "-": sub, "*": mul}


def point(tree, x):
    if type(tree) is int:
        return tree
    if tree == "x":
        return x
    if tree[0] == "if":
        _, relation, a, b, c, yes, no = tree
        return point(yes if TESTS[relation](a*x**2 + b*x + c, 0) else no, x)
    op, left, right = tree
    return OPS[op](point(left, x), point(right, x))


def check(n, tree):
    answer = solve(n, tree)
    assert type(answer) is int and answer == sum(point(tree, i) for i in range(n)), (n, tree)


def generate(rng, height, degree):
    if height == 0 or rng.randrange(6) == 0:
        if degree and rng.randrange(2):
            return "x"
        return rng.choice((-10**6, -5, -1, 0, 2, 10**6))
    op = rng.choice(("+", "-", "*", "*", "if", "if", "if"))
    if op == "if":
        a = rng.randint(-3, 3)
        u, v = rng.randrange(-3, 19), rng.randrange(-3, 19)
        b, c = (-a*(u+v), a*u*v + rng.randint(-1, 1)) if a else (rng.randint(-4, 4), v)
        return ("if", rng.choice(tuple(TESTS)), a, b, c,
                generate(rng, height-1, degree), generate(rng, height-1, degree))
    first = rng.randint(0, degree) if op == "*" else degree
    second = degree - first if op == "*" else degree
    return op, generate(rng, height-1, first), generate(rng, height-1, second)


def deep(extra):
    tree = ("*", ("*", ("*", "x", "x"), "x"), "x")
    for i in range(19):
        fallback = ("-", ("*", "x", "x"), 42) if extra and i == 18 else -i
        root = i + 3
        tree = ("if", "!=", 1, -2*root, root*root, tree, fallback)
    return tree


def main():
    assert solve(12, ("if", "<", 0, 1, -10, ("*", 2, "x"), 25)) == 140
    cap = 10**30
    coefficients = (
        (0, 0, 0), (0, 0, cap), (0, 0, -cap), (0, 1, -cap), (0, -1, cap),
        (0, -4, 12), (0, 3, -13), (1, 0, 0), (1, -30, 225), (1, -15, 56),
        (1, -14, 49), (-1, 14, -49), (4, -12, 9), (4, -12, 8), (-1, 17, -42),
        (cap, -cap, 0), (-cap, cap, cap), (1, -cap, -cap), (-1, cap, -cap),
    )
    deep_product = ("*", deep(False), deep(True))  # 95 nodes, depth 24, degree 8.
    rng = Random(813923)
    for n in range(17):
        check(n, "x")
        check(n, -1000000)
        check(n, deep_product)
        check(n, ("if", "==", 0, 1, -5, deep(False), ("*", "x", "x")))
        check(n, ("if", "==", 1, -16, 64, ("*", ("+", 4, "x"), "x"), 0))
        for op in TESTS:
            for a, b, c in coefficients:
                branch = ("if", op, a, b, c, ("+", 4, "x"), ("-", -3, "x"))
                check(n, branch)
                # Two independent sets of holes must stay aligned inside a product.
                factor = ("if", "==", 1, -15, 26, -5, ("*", "x", 3))
                check(n, ("*", branch, factor))
        for _ in range(42):
            check(n, generate(rng, 4, 8))
    print("All lengths, comparisons, masked products and generated trees passed.")


if __name__ == "__main__":
    main()
