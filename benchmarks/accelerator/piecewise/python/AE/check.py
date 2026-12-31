"""Literal comparisons and algebraic controls for the conditional sum."""

import operator
import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


RELATIONS = {
    "<": operator.lt, "<=": operator.le, "==": operator.eq,
    "!=": operator.ne, ">=": operator.ge, ">": operator.gt,
}
ARITHMETIC = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def literal(tree, x):
    if type(tree) is int:
        return tree
    if tree == "x":
        return x
    if tree[0] == "if":
        _, op, a, b, c, yes, no = tree
        branch = yes if RELATIONS[op](a * x * x + b * x + c, 0) else no
        return literal(branch, x)
    op, left, right = tree
    return ARITHMETIC[op](literal(left, x), literal(right, x))


def check(n, tree, expected):
    actual = solve(n, tree)
    assert type(actual) is int and actual == expected, (n, tree, actual, expected)


def product(parts):
    parts = iter(parts)
    result = next(parts)
    for part in parts:
        result = ("*", result, part)
    return result


def random_tree(rng, depth, degree):
    if not depth or rng.randrange(6) == 0:
        if degree and rng.randrange(2):
            return "x"
        return rng.choice((0, 1, -1, 10**6, -10**6, rng.randint(-19, 19)))
    op = rng.choice(("*", "*", "+", "-", "if", "if", "if"))
    if op == "if":
        a = rng.choice((-7, -1, 0, 0, 1, 3))
        u, v = rng.randint(-2, 24), rng.randint(-2, 24)
        if a:
            b, c = -a * (u + v), a * u * v + rng.randint(-1, 1)
        else:
            b = rng.randint(-4, 4)
            c = -b * u + rng.randint(-1, 1)
        return ("if", rng.choice(tuple(RELATIONS)), a, b, c,
                random_tree(rng, depth - 1, degree),
                random_tree(rng, depth - 1, degree))
    left = right = degree
    if op == "*":
        left = rng.randrange(degree + 1)
        right = degree - left
    return (op, random_tree(rng, depth - 1, left),
            random_tree(rng, depth - 1, right))


def small_cases():
    yield 12, ("if", "<", 0, 1, -10, ("*", 2, "x"), 25)
    for relation in RELATIONS:
        for a in (-2, -1, 0, 1, 2):
            for b in (-14, -5, 0, 5, 14):
                for c in (-17, -1, 0, 1, 17):
                    yield 19, ("if", relation, a, b, c, ("-", 2, "x"), -3)

    large = 10**28
    x8 = product(["x"] * 8)
    for op in RELATIONS:
        for scale in (-large, large):
            for delta in (-1, 0, 1):
                yield 17, ("if", op, scale, -10 * scale, 25 * scale + delta, x8, -7)
        for coeffs in ((-2, 13, -21), (4, -20, 25), (0, -3, 11),
                       (1, -12, 20), (0, 0, 0), (0, 0, -1)):
            yield 23, ("if", op, *coeffs, x8, ("-", 0, x8))

    p = ("if", "!=", 1, -15, 44, ("-", 9, "x"), 17)
    q = ("if", "<=", -1, 11, -18, ("+", "x", 7), 0)
    mixed = product([p, q] * 4)
    for n in (0, 1, 2, 7, 8, 9, 10, 11, 12, 23, 39):
        yield n, mixed
        yield n, ("-", mixed, mixed)
        yield n, ("+", ("*", x8, ("if", "==", 1, -14, 49, 1, 0)), -5)
        yield n, ("-", x8, ("*", 3, "x"))

    # A 95-node tree, with many active boundaries in both halves.
    arms = []
    for side in (-1, 1):
        arm = side
        for i in range(11):
            arm = ("+", arm, ("if", "==", 1, -2 * i, i * i, side, 0))
        arms.append(("-", arm, 3))
    yield 28, ("*", *arms)

    scale = product([-10**6] * 20)
    steep = ("*", ("-", 3, "x"), scale)
    yield 35, ("*", steep, ("-", 5, "x"))
    yield 16, ("*", ("+", steep, "x"), ("+", steep, "x"))

    rng = Random(171903)
    for _ in range(240):
        yield rng.randrange(37), random_tree(rng, 5, 8)


def tail_cases():
    # A guard makes the prefix contribution zero. Enumerate only the last
    # 44 indices to check close roots where coefficients approach their limit.
    n = 10**15
    start = n - 44
    for op in RELATIONS:
        for a in (-1, 1):
            for u, v in ((n - 2, n - 2), (n - 7, n - 6), (start, n)):
                for offset in (-1, 0, 1):
                    rate = ("if", op, a, -a * (u + v), a * u * v + offset, "x", -1)
                    body = ("*", rate, ("+", "x", 3))
                    tree = ("if", ">=", 0, 1, -start, body, 0)
                    yield n, tree, sum(literal(body, x) for x in range(start, n))


def wide_cases():
    n = 10**15
    yield n, product(["x"] * 3), (n * (n - 1) // 2) ** 2

    # The forward difference of the nine-factor falling product is nine
    # times the corresponding eight-factor product.
    def ninth(x):
        value = 1
        for i in range(9):
            value *= x - i
        return value

    lo, hi = n // 4, n - 13
    falling = product(("-", "x", j) for j in range(8))
    gate = ("if", ">=", -1, lo + hi - 1, -lo * (hi - 1), falling, 0)
    yield n, gate, (ninth(hi) - ninth(lo)) // 9

    u, v = n - 75, n - 1
    spike = ("if", "==", 1, -u - v, u * v, product(["x"] * 8), -7)
    yield n, spike, u**8 + v**8 - 7 * (n - 2)

    r = n // 3
    narrow = ("if", ">", -4, 8 * r, 1 - 4 * r * r, "x", -1)
    yield n - 1, narrow, r - (n - 2)

    left = ("if", "<=", 0, -1, lo, "x", 0)
    right = ("if", "<", 0, 1, -hi, -2, 0)
    yield n - 2, ("*", left, right), -(hi - lo) * (lo + hi - 1)

    tangent = ("if", "!=", -1, 2 * r, -r * r, "x", 0)
    yield n, tangent, n * (n - 1) // 2 - r
    yield n, ("if", "<", 1, -n, 0, 5, -2), 5 * (n - 1) - 2

    # Two positive values, at zero and one, before a very distant second root.
    yield n, ("if", ">", 1, -(10**30), 10**30, 9, 0), 18


if __name__ == "__main__":
    for small, (n, tree) in enumerate(small_cases(), 1):
        check(n, tree, sum(literal(tree, x) for x in range(n)))
    for tails, (n, tree, expected) in enumerate(tail_cases(), 1):
        check(n, tree, expected)
    for wide, (n, tree, expected) in enumerate(wide_cases(), 1):
        check(n, tree, expected)
    print(small, "small cases,", tails, "tails and", wide, "analytic checks passed")
