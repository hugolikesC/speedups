"""Compare with literal costs and independently derived large totals."""

from math import prod
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


RELATIONS = ("<", "<=", "==", "!=", ">=", ">")


def literal(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, rel, a, b, c, yes, no = node
        y = a * x * x + b * x + c
        tests = (y < 0, y <= 0, y == 0, y != 0, y >= 0, y > 0)
        return literal(yes if tests[RELATIONS.index(rel)] else no, x)
    left = literal(node[1], x)
    right = literal(node[2], x)
    if node[0] == "+":
        return left + right
    if node[0] == "-":
        return left - right
    return left * right


def shape(node):
    if node == "x":
        return 1, 1, 1
    if type(node) is int:
        assert abs(node) <= 10**6
        return 0, 1, 1
    if node[0] == "if":
        assert len(node) == 7 and node[1] in RELATIONS
        assert all(type(v) is int and abs(v) <= 10**30 for v in node[2:5])
    else:
        assert len(node) == 3 and node[0] in ("+", "-", "*")
    a, b, c = shape(node[-2])
    d, e, f = shape(node[-1])
    return (a + d if node[0] == "*" else max(a, d)), max(b, e) + 1, c + f + 1


def verify(n, expr, expected):
    degree, depth, size = shape(expr)
    assert degree <= 8 and depth <= 24 and size <= 95
    assert 0 <= n <= 10**15
    got = solve(n, expr)
    assert type(got) is int and got == expected, (n, expr, got, expected)


def compare(n, expr):
    verify(n, expr, sum(literal(expr, x) for x in range(n)))


def product(factors):
    if len(factors) == 1:
        return factors[0]
    mid = len(factors) // 2
    return "*", product(factors[:mid]), product(factors[mid:])


def full_tree():
    # Twenty-four pairs of separated singletons yield 96 internal cuts
    # across a full 95-node addition tree on the domain [0, 97).
    terms = []
    for j in range(24):
        lo = 2 * j + 1
        hi = lo + 48
        terms.append(("if", "==", 1, -lo - hi, lo * hi, j + 1, -j))
    while len(terms) > 1:
        right = terms.pop()
        left = terms.pop()
        terms.insert(0, ("+", left, right))
    return terms[0]


def small_boundaries():
    # Include no real roots, adjacent roots, half-integers, a repeated
    # root and quadratics with exactly one integral root on either side.
    guards = (
        (0, 0, 0), (0, 0, -3), (0, 0, 5), (0, 1, 0),
        (0, -1, 9), (0, 3, -20), (0, -5, 11), (0, 4, 7),
        (1, 0, 0), (-1, 0, 0), (1, -14, 49), (1, -15, 56),
        (-1, 17, -70), (1, -10, 26), (1, -12, 34), (4, -8, 3),
        (2, -13, 21), (2, -17, 21), (2, -8, 6), (-2, -9, 0),
        (1, -22, 0), (1, -23, 0), (1, -11, -26), (7, 19, 11),
        (10**30, -10**30, 1), (1, -10**30, 10**30),
        (10**28, -12 * 10**28, 36 * 10**28 - 1),
    )
    yes = ("*", ("+", "x", 2), ("-", "x", 4))
    no = ("-", 5, "x")
    count = 0
    for a, b, c in guards:
        for rel in RELATIONS:
            for n in (0, 1, 2, 9, 23):
                compare(n, ("if", rel, a, b, c, yes, no))
                count += 1
    assert count >= 370

    # Overlay an isolated pair of points on branches with internal cuts.
    front = ("if", "<=", 1, -20, 64, ("*", "x", "x"), -9)
    back = ("if", "==", 1, -21, 54, ("+", 1, "x"), 2)
    a = ("if", "!=", 1, -23, 60, front, back)
    b = ("if", ">", -1, 16, -39, back, front)
    for n in (1, 3, 4, 16, 20, 21, 28):
        for expr in (a, b, ("*", a, b), ("-", a, a), ("+", a, b), ("*", a, a)):
            compare(n, expr)


def sample(rng, degree, depth):
    if not depth or rng.randrange(8) == 0:
        if degree and rng.randrange(2):
            return "x"
        return rng.choice((-10**6, -17, -1, 0, 2, 19, 10**6))
    op = rng.choice(("+", "-", "*", "*", "if", "if", "if"))
    left = right = degree
    if op == "*":
        left = rng.randrange(degree + 1)
        right -= left
    u = sample(rng, left, depth - 1)
    v = sample(rng, right, depth - 1)
    if op != "if":
        return op, u, v
    a = rng.choice((-5, -1, 0, 0, 1, 3))
    x, y = rng.randrange(-5, 30), rng.randrange(-5, 30)
    if a:
        b, c = -a * (x + y), a * x * y + rng.choice((0, 0, 0, 1, -2))
    else:
        b = rng.randrange(-5, 6)
        c = -b * x + rng.randrange(-1, 2)
    return "if", rng.choice(RELATIONS), a, b, c, u, v


def mixed_tests():
    rng = Random(783129)
    for _ in range(240):
        compare(rng.randrange(2, 39), sample(rng, 8, 5))
    for d in range(1, 9):
        poly = product([("-", k, "x") for k in range(d)])
        compare(29, poly)
        compare(29, ("-", 7, poly))
        compare(29, product([-10**6] * (48 - d) + ["x"] * d))
    compare(13, product([10**6] * 48))
    compare(12, ("if", "<", 0, 1, -10, ("*", 2, "x"), 25))
    tree = full_tree()
    assert shape(tree)[2] == 95
    compare(97, tree)
    # Every enclosing guard can hide interior pieces of its child.
    nested = "x"
    for j in range(1, 24):
        nested = ("if", "!=", 1, -100, j * (100 - j), nested, -j)
    assert shape(nested)[1] == 24
    compare(101, nested)


def huge_tests():
    n = 10**15
    # Sum x falling d via the hockey-stick identity for binomial coefficients.
    for d in range(1, 9):
        poly = product([("-", "x", j) for j in range(d)])
        answer = prod(n - j for j in range(d + 1)) // (d + 1)
        verify(n, poly, answer)
    verify(n, product([-10**6] * 47 + ["x"]), (-10**6)**47 * n * (n - 1) // 2)
    # A finite difference telescopes even at the largest allowed degree.
    eighth = product(["x"] * 8)
    shifted = product([("+", "x", 1)] * 8)
    verify(n - 37, ("-", shifted, eighth), (n - 37)**8)

    r = n - 2
    verify(n, ("if", "==", 1, -2 * r, r * r, eighth, 0), r**8)
    large = product([-10**6] * 39 + ["x"] * 8)
    verify(n, ("if", "==", 0, n, -n * r, large, 0), (-10**6)**39 * r**8)
    verify(n, ("if", ">=", -1, 2 * r, 1 - r * r, "x", 0), 3 * r)
    verify(n, ("if", "<", 1, -2 * r, r * r - 2, "x", 0), 3 * r)
    verify(n, ("if", "!=", 1, -2 * r, r * r - 2, -4, 29), -4 * n)

    cut = n // 3 + 17
    # The first cut includes x = cut. The other two switches are singletons.
    tier = ("if", ">=", 0, -1, cut, 3, -5)
    spike = ("if", "==", 1, -(cut + r), cut * r, 17, 2)
    base = 3 * (cut + 1) - 5 * (n - cut - 1)
    verify(n, ("*", tier, spike), 2 * base + 15 * (3 - 5))
    # The only two integer roots are neighbors at the right edge.
    verify(n, ("if", "==", 1, -2 * r - 1, r * (r + 1), "x", 0), 2 * r + 1)
    # At the apparent cut the quadratic term still leaves the test positive.
    verify(n, ("if", "<", 1, -10**30, 10**30, 1, 0), n - 2)
    verify(n, ("if", "<", 0, n, -n * cut - 1, 1, 0), cut + 1)
    verify(n, full_tree(), sum(2 * (j + 1) - (n - 2) * j for j in range(24)))


def shifted_windows():
    # The leading condition makes the entire prefix zero. Inspect only
    # fifteen live indices, with the discriminant small by cancellation.
    n = 10**15 - 37
    base = n - 15
    x, y = n - 10, n - 5
    pos = product([("+", "x", 3)] * 8)
    neg = ("-", 1, product(["x"] * 7))
    for sign in (-1, 1):
        for change in (-1, 0, 1, 6, 7):
            b = -sign * (x + y)
            c = sign * (x * y + change)
            for rel in RELATIONS:
                cost = ("if", rel, sign, b, c, pos, neg)
                gated = ("if", ">=", 0, 1, -base, cost, 0)
                verify(n, gated, sum(literal(cost, i) for i in range(base, n)))


if __name__ == "__main__":
    small_boundaries()
    mixed_tests()
    huge_tests()
    shifted_windows()
