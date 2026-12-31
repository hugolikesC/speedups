"""Independent literal comparisons and closed controls for long horizons."""

from math import comb, factorial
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
    op = node[0]
    if op == "if":
        _, relation, a, b, c, yes, no = node
        p = a * x * x + b * x + c
        choose = {"<": p < 0, "<=": p <= 0, "==": p == 0,
                  "!=": p != 0, ">=": p >= 0, ">": p > 0}
        return literal(yes if choose[relation] else no, x)
    u, v = literal(node[1], x), literal(node[2], x)
    if op == "+":
        return u + v
    if op == "-":
        return u - v
    assert op == "*"
    return u * v


def shape(node, depth=1):
    assert depth <= 24
    if type(node) is int:
        assert abs(node) <= 10**6
        return 1, 0
    if type(node) is str:
        assert node == "x"
        return 1, 1
    assert type(node) is tuple
    if node[0] == "if":
        _, relation, a, b, c, left, right = node
        assert relation in RELATIONS
        assert all(type(k) is int and abs(k) <= 10**30 for k in (a, b, c))
    else:
        op, left, right = node
        assert op in ("+", "-", "*")
    n1, d1 = shape(left, depth + 1)
    n2, d2 = shape(right, depth + 1)
    return n1 + n2 + 1, d1 + d2 if node[0] == "*" else max(d1, d2)


def check(n, expr, expected=None):
    count, degree = shape(expr)
    assert count <= 95 and degree <= 8 and 0 <= n <= 10**15
    if expected is None:
        assert n <= 64
        expected = sum(literal(expr, x) for x in range(n))
    actual = solve(n, expr)
    assert type(actual) is int and actual == expected, (n, expr, actual, expected)


def random_tree(rng, depth, degree):
    if not depth or rng.randrange(7) == 0:
        return "x" if degree and rng.randrange(2) else rng.randint(-30, 30)
    op = rng.choice(("+", "-", "*", "*", "if", "if"))
    if op == "if":
        relation = rng.choice(RELATIONS)
        if rng.randrange(2):
            low, high = rng.randint(-4, 26), rng.randint(-4, 26)
            a = rng.choice((-2, -1, 1, 3))
            b = -a * (low + high)
            c = a * low * high
        else:
            a, b, c = rng.randint(-3, 3), rng.randint(-10, 10), rng.randint(-40, 40)
        return ("if", relation, a, b, c, random_tree(rng, depth-1, degree),
                random_tree(rng, depth-1, degree))
    da = rng.randint(0, degree) if op == "*" else degree
    db = degree - da if op == "*" else degree
    left = random_tree(rng, depth-1, da)
    right = left if da == db and rng.randrange(5) == 0 else random_tree(rng, depth-1, db)
    return op, left, right


def small():
    comparisons = 0
    yes = ("+", ("*", "x", "x"), 11)
    no = ("-", -5, ("*", 3, "x"))
    guards = (
        (0, 0, 0), (0, 0, -7), (0, 0, 1), (0, 2, -7), (0, -3, 9),
        (0, 1, 0), (0, -1, 0), (1, 0, 0), (1, -7, 12), (-1, 7, -12),
        (1, -10, 25), (-1, 10, -25), (2, -7, 3), (6, -7, 2), (1, 1, 3),
        (-1, 0, -3), (1, -3, -4), (1, -4, 0), (-1, 4, 0), (-2, 3, 2),
        (10**30, -10**30, 0), (1, -10**30, 10**30), (0, -10**30, 10**30),
    )
    for relation in RELATIONS:
        for a, b, c in guards:
            for n in (0, 1, 4, 6, 17):
                check(n, ("if", relation, a, b, c, yes, no))
                comparisons += 1
    rng = Random(76129)
    for _ in range(640):
        check(rng.randint(1, 33), random_tree(rng, 5, 8))
        comparisons += 1

    # The same guard in disjoint subexpressions, with coincident cuts.
    choice = ("if", "==", -1, 15, -54, yes, no)
    other = ("if", "!=", 1, -15, 54, no, yes)
    for expr in (("*", choice, choice), ("-", choice, other),
                 ("+", choice, ("*", 0, other)), ("-", 3, ("-", no, yes)),
                 ("-", ("*", "x", "x"), ("*", ("+", "x", 1), ("-", "x", 1)))):
        check(27, expr)
        comparisons += 1
    return comparisons


def large():
    horizon = 10**15
    # The sum of falling factorials follows by counting subsets by their
    # largest member. Truncate both ends to exercise nonzero lower limits.
    product = 1
    for k in range(1, 9):
        product = ("*", product, ("-", "x", k-1))
        for n in (horizon-1, horizon):
            a, b = n // 5 + 7, n - 31
            expr = ("if", ">=", -1, a+b, -a*b, product, 0)
            check(n, expr, factorial(k) * (comb(b+1, k+1) - comb(a, k+1)))

    n = horizon
    u, v = n - 2, n - 1
    check(n, ("if", "==", -1, u+v, -u*v, product, -3),
          literal(product, u) + literal(product, v) - 3 * (n-2))
    check(n, ("if", "!=", 1, -2*v, v*v, "x", -1000000),
          n * (n-1) // 2 - v - 1000000)

    # Strictly inside a narrow region about a half-integer centre.
    m = n // 3
    centre = 2*m + 1
    check(n, ("if", "<", 4, -4*centre, centre*centre-2, "x", 0), 2*m+1)
    check(n, ("if", "==", 4, -4*centre, centre*centre, -11, 7), 7*n)
    check(n, ("if", ">", 0, -10**30, 10**30, 1, 4), 4*n-3)

    # Overlapping regions weighted by x. Expand the two indicators and
    # count their intersection separately.
    a, b, c, d = n//7, n//3, n//2, n-3
    first = ("if", "<=", 1, -(a+c), a*c, 7, -3)
    second = ("if", ">", -1, b+d, -b*d, -5, 2)

    def series(lo, hi):
        return (hi-lo) * (lo+hi-1) // 2

    expected = (-6 * series(0, n) + 20 * series(a, c+1)
                + 21 * series(b+1, d) - 70 * series(b+1, c+1))
    check(n, ("*", ("*", first, second), "x"), expected)

    # Independent Newton sums for a dense signed polynomial of degree eight.
    polynomial = ("-", 4, "x")
    for root in (-2, 5, 8, 33, 170, -81, 19):
        polynomial = ("*", polynomial, ("+", root, "x"))
    differences = [literal(polynomial, k) for k in range(9)]
    want = 0
    for order in range(9):
        want += differences[0] * comb(n, order+1)
        differences = [y-x for x, y in zip(differences, differences[1:])]
    check(n, polynomial, want)
    check(n, ("-", polynomial, polynomial), 0)

    # All 95 nodes and depth 24. Each exceptional point belongs to
    # exactly one of 24 distinct pairs, including both domain endpoints.
    factors = []
    expected = n
    for k in range(24):
        lo, hi = 2*k, n-1-2*k
        replacement = -k-1
        factors.append(("if", "==", 1, -lo-hi, lo*hi, replacement, 1))
        expected += 2 * (replacement - 1)
    expr = ("*", ("*", factors[0], factors[1]), ("*", factors[2], factors[3]))
    for factor in factors[4:]:
        expr = ("*", expr, factor)
    check(n, expr, expected)


def shift_guards(node, offset):
    """Move all comparison roots by offset but keep costs in absolute x."""
    if type(node) is not tuple:
        return node
    left = shift_guards(node[-2], offset)
    right = shift_guards(node[-1], offset)
    if node[0] != "if":
        return (node[0], left, right)
    _, op, a, b, c, _, _ = node
    return ("if", op, a, b - 2*a*offset, c + offset*(a*offset - b), left, right)


def narrow_windows():
    rng = Random(8703)
    for trial in range(48):
        start = 10**15 // 3 + trial
        expr = shift_guards(random_tree(rng, 5, 8), start)
        # Use a linear guard to suppress the entire long prefix.
        wrapped = ("if", "<", 0, 1, -start, 0, expr)
        stop = start + 23
        check(stop, wrapped, sum(literal(expr, i) for i in range(start, stop)))


if __name__ == "__main__":
    count = small()
    large()
    narrow_windows()
    print(count, "small comparisons, 25 analytic controls and 48 narrow windows passed")
