"""Small literal comparisons and independent large integer identities."""

from math import comb
from operator import eq, ge, gt, le, lt, ne
from pathlib import Path
from random import Random
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


RELATIONS = {"<": lt, "<=": le, "==": eq, "!=": ne, ">=": ge, ">": gt}


def literal(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, test, a, b, c, yes, no = node
        selected = RELATIONS[test](a * x**2 + b * x + c, 0)
        return literal(yes if selected else no, x)
    op, left, right = node
    u = literal(left, x)
    v = literal(right, x)
    if op == "+":
        return u + v
    if op == "-":
        return u - v
    assert op == "*"
    return u * v


def shape(node):
    if type(node) is int:
        assert abs(node) <= 1000000
        return 0, 1, 1
    if node == "x":
        return 1, 1, 1
    assert type(node) is tuple
    if node[0] == "if":
        _, test, a, b, c, left, right = node
        assert test in RELATIONS
        assert all(type(v) is int and abs(v) <= 10**30 for v in (a, b, c))
    else:
        op, left, right = node
        assert op in ("+", "-", "*")
    p, h, m = shape(left)
    q, k, n = shape(right)
    degree = p + q if node[0] == "*" else max(p, q)
    return degree, max(h, k) + 1, m + n + 1


def verify(n, expr, answer):
    degree, depth, size = shape(expr)
    assert 0 <= n <= 10**15 and degree <= 8 and depth <= 24 and size <= 95
    actual = solve(n, expr)
    assert type(actual) is int and actual == answer, (n, expr, actual, answer)


def random_tree(rng, depth, degree):
    if depth == 0 or rng.randrange(7) == 0:
        return "x" if degree and rng.randrange(2) else rng.choice((-19, -1, 0, 1, 7))
    op = rng.choice(("if", "if", "+", "-", "*"))
    d1 = rng.randint(0, degree) if op == "*" else degree
    d2 = degree - d1 if op == "*" else degree
    left = random_tree(rng, depth - 1, d1)
    right = random_tree(rng, depth - 1, d2)
    if op != "if":
        return op, left, right
    p, q = rng.randint(-12, 42), rng.randint(-12, 42)
    scale = rng.choice((-10**25, -3, -1, 1, 2, 10**25))
    if rng.randrange(3) == 0:
        a, b, c = 0, scale, -p * scale
    else:
        a, b, c = scale, -scale * (p + q), scale * p * q
    c += rng.choice((-1, 0, 0, 1))
    return "if", rng.choice(tuple(RELATIONS)), a, b, c, left, right


def eighth(node):
    for _ in range(3):
        node = ("*", node, node)
    return node


def spikes():
    # 24 distinct singleton guards and 23 products fill all 95 nodes.
    terms = [("if", "==", 1, -2 * j, j * j, 3, -2) for j in range(24)]
    while len(terms) > 1:
        merged = [("*", u, v) for u, v in zip(terms[::2], terms[1::2])]
        if len(terms) & 1:
            merged.append(terms[-1])
        terms = merged
    return terms[0]


def short_inputs():
    # Exercise every power prefix separately and with two nonzero endpoints.
    power = 1
    for degree in range(9):
        for stop in range(2, 12):
            yield stop, power
        yield 23, ("if", "<=", 1, -18, 65, power, 0)
        power = ("*", power, "x")
    guards = (
        (0, 0, 0), (0, 0, 9), (0, 0, -9), (0, 1, 0), (0, -1, 0),
        (0, 5, -10), (0, -3, 12), (0, 3, 4), (0, -5, 11),
        (1, 0, 0), (-1, 0, 0), (1, -6, 9), (-1, 6, -9),
        (1, -9, 20), (-1, 9, -20), (1, 1, 1), (1, -3, -4),
        (2, -7, 3), (-2, 7, -3), (2, -17, 13), (1, -16, 64),
        (10**30, -(10**30), -1), (-(10**30), 10**30, 1),
    )
    for test in RELATIONS:
        for a, b, c in guards:
            expr = ("if", test, a, b, c, ("-", ("*", "x", "x"), 3),
                    ("-", 11, ("*", "x", 3)))
            for n in (0, 1, 5, 17):
                yield n, expr
            yield 17, ("*", expr, ("-", "x", 1))

    # The first two tests share both roots, while the last overlaps one side.
    for u in RELATIONS:
        for v in RELATIONS:
            p = ("if", u, 1, -13, 36, ("+", "x", 4), ("-", "x", 12))
            q = ("if", v, -2, 26, -72, ("*", "x", "x"), "x")
            r = ("if", ">=", 1, -18, 80, -1, 0)
            yield 19, ("-", ("*", p, q), ("+", r, p))
            yield 14, ("if", u, 1, -13, 36, ("*", q, r), ("-", q, r))

    dense = eighth(("-", "x", 5))
    for n in (1, 2, 9, 16, 31):
        yield n, ("if", "<", 1, -18, 45, dense, -6)
        yield n, ("-", dense, dense)
        yield n, ("*", dense, ("if", "!=", 1, -14, 49, -3, 0))
    deep = "x"
    for i in range(23):
        deep = ("if", "<", 0, 1, -i - 1, i, deep)
    yield 27, deep
    yield 48, spikes()
    rng = Random(61037)
    for _ in range(300):
        yield rng.randint(0, 48), random_tree(rng, 5, 8)


def long_inputs():
    n = 10**15
    # Telescoping eighth powers and a falling factorial of degree eight.
    yield n, ("-", eighth(("+", "x", 1)), eighth("x")), n**8
    falling = "x"
    for i in range(1, 8):
        falling = ("*", falling, ("-", "x", i))
    yield n - 1, falling, 40320 * comb(n - 1, 9)

    # A single spike on a repeated root, with negative cost elsewhere.
    m = n // 2
    spike = ("if", "==", 1, -2 * m, m * m, eighth(("+", "x", 7)), -4)
    yield n, spike, (m + 7)**8 - 4 * (n - 1)

    # Sum x² by expressing it as 2*C(x,2) + C(x,1).
    def squares(k):
        return 2 * comb(k, 3) + comb(k, 2)

    a, b = n // 3, n - 3
    band = ("if", "<", 1, -(a + b), a * b, ("*", "x", "x"), 0)
    scale = ("if", ">=", 0, 1, -m, 3, -2)
    amount = 3 * (squares(b) - squares(m)) - 2 * (squares(m) - squares(a + 1))
    yield n - 1, ("*", band, scale), amount

    # Exactly the last three points qualify. The central point pays a fee.
    v = n - 2
    local = ("if", "!=", 0, -1, v, "x", -1000000)
    end = ("if", ">=", -1, 2 * v, 1 - v * v, local, -2)
    yield n, end, 2 * v - 1000000 - 2 * (n - 3)

    # n*(x+1)*(x-r)+x changes sign between r-1 and r.
    r = n - 7
    tilted = ("if", "<=", n, n * (1 - r) + 1, -n * r, 17, -8)
    yield n - 3, tilted, 17 * r - 8 * (n - 3 - r)

    # The same consecutive roots appear with opposite leading signs.
    u, v = n - 5, n - 4
    p = ("if", "==", -1, u + v, -u * v, "x", 0)
    q = ("if", "!=", 1, -(u + v), u * v, 6, -3)
    yield n, ("*", p, q), -3 * (u + v)

    # Exactly one factor differs at each of the first 24 positions.
    yield n, spikes(), 24 * 3 * (-2)**23 + (n - 24) * (-2)**24


if __name__ == "__main__":
    small = large = 0
    for length, tree in short_inputs():
        assert length <= 48
        verify(length, tree, sum(literal(tree, x) for x in range(length)))
        small += 1
    for length, tree, answer in long_inputs():
        verify(length, tree, answer)
        large += 1
    print(f"Passed {small} literal comparisons and {large} large analytic checks")
