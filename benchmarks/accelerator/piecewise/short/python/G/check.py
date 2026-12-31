"""Compare against a scalar interpreter with no vector operations."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def at(expr, x):
    if isinstance(expr, int):
        return expr
    if expr == "x":
        return x
    if expr[0] == "if":
        _, op, a, b, c, yes, no = expr
        y = a * x**2 + b * x + c
        accepted = {"<": y < 0, "<=": y <= 0, "==": y == 0,
                    "!=": y != 0, ">": y > 0, ">=": y >= 0}
        return at(yes if accepted[op] else no, x)
    op, left, right = expr
    u, v = at(left, x), at(right, x)
    if op == "+":
        return u + v
    if op == "-":
        return u - v
    assert op == "*"
    return u * v


def compare(n, expr):
    expected = sum(at(expr, x) for x in range(n))
    got = solve(n, expr)
    assert type(got) is int and got == expected, (n, expr, expected, got)


OPS = ("<", "<=", "==", "!=", ">=", ">")


def random_tree(rng, depth, degree):
    if depth == 0:
        return "x" if degree and rng.randrange(2) else rng.randint(-1000000, 1000000)
    op = rng.choice(("+", "-", "*", "*", "if", "if"))
    left = right = degree
    if op == "*":
        left = rng.randint(0, degree)
        right = degree - left
    u = random_tree(rng, depth - 1, left)
    v = random_tree(rng, depth - 1, right)
    if op == "if":
        sign = rng.choice((-1, 0, 1))
        i, j = rng.randrange(-1, 17), rng.randrange(-1, 17)
        return ("if", rng.choice(OPS), sign, -sign * (i + j), sign * i * j, u, v)
    return op, u, v


def full_tree():
    # 45 nodes on the left, 49 on the right and one final product.
    left = "x"
    for _ in range(7):
        left = ("*", left, "x")
    for i in range(15):
        left = ("if", "!=", 1, -2*i, i*i, left, i - 8)
    terms = [(-1)**i * 1000000 for i in range(25)]
    while len(terms) > 1:
        terms = [("*", terms[i], terms[i+1]) if i+1 < len(terms) else terms[i]
                 for i in range(0, len(terms), 2)]
    return ("*", left, terms[0])


def check():
    example = ("if", "<", 0, 1, -10, ("*", 2, "x"), 25)
    assert solve(12, example) == 140
    limit = 10**30
    near_limit = full_tree()
    for n in range(17):
        for expr in (0, -1000000, "x", example, near_limit, ("*", "x", "x")):
            compare(n, expr)
        # Repeated and adjacent roots, no roots, noninteger roots, constant
        # and linear tests, symmetric masks and full coefficient magnitudes.
        for a, b, c in ((1, -8, 16), (-1, 9, -20), (1, 0, 1), (3, -7, 1),
                        (0, 0, 0), (0, -1, 4), (1, 1-n, n), (-1, n-1, 0),
                        (-limit, limit, limit), (limit, -limit, 0)):
            for op in OPS:
                gate = ("if", op, a, b, c, -5, 7)
                compare(n, gate)
                compare(n, ("*", gate, ("if", ">", 0, 1, -3, ("-", 3, "x"), "x")))
    rng = Random(317123)
    for i in range(425):
        compare(i % 17, random_tree(rng, 4, 8))
    print("Checks passed")


if __name__ == "__main__":
    check()
