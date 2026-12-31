"""Check the scalar planner against enumeration and closed forms."""

import random
import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


RELATIONS = ("==", "!=", "<", ">", "<=", ">=", "*")
LIMIT = 1_000_000


def holds(x, op, y):
    if op == "==":
        return x == y
    if op == "!=":
        return x != y
    if op == "<":
        return x < y
    if op == ">":
        return x > y
    if op == "<=":
        return x <= y
    if op == ">=":
        return x >= y
    assert op == "*"
    return True


def calculate(expr, selection):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return selection[a][b]
    x, y = calculate(a, selection), calculate(b, selection)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def brute(tables, edges, expr):
    total = 0
    for selection in product(*tables):
        for child, (p, a, op, b) in enumerate(edges, 1):
            if not holds(selection[p][a], op, selection[child][b]):
                break
        else:
            total += calculate(expr, selection)
    return total


def check(tables, edges, expr, expected=None):
    if expected is None:
        expected = brute(tables, edges, expr)
    actual = solve(tables, edges, expr)
    assert type(actual) is int and actual == expected, (
        expr, edges, tuple(map(len, tables)), actual, expected
    )


def col(i, k):
    return "col", i, k


def combine(op, terms):
    if len(terms) == 1:
        return terms[0]
    cut = len(terms) // 2
    return op, combine(op, terms[:cut]), combine(op, terms[cut:])


def formula(rng, n, leaves):
    if leaves == 1:
        if rng.randrange(4):
            return col(rng.randrange(n), rng.randrange(4))
        return rng.choice((-LIMIT, -4, -1, 0, 1, 3, LIMIT))
    cut = rng.randrange(1, leaves)
    return (rng.choice(("+", "-", "*", "*")),
            formula(rng, n, cut), formula(rng, n, leaves - cut))


def random_checks():
    rng = random.Random(510798)
    # A parent value of zero admits the indicated child value. Some trials
    # use these on the first row to force a complete selection at depth.
    witness = {"==": 0, "!=": 1, "<": 1, ">": -1, "<=": 0, ">=": 0, "*": 0}
    for trial in range(840):
        n = 1 + rng.randrange(8)
        planted = trial % 3 == 0
        edges = []
        for i in range(1, n):
            p = rng.randrange(i)
            op = RELATIONS[(trial + 3 * i) % len(RELATIONS)]
            a, b = (0, 1) if planted else (rng.randrange(4), rng.randrange(4))
            edges.append((p, a, op, b))

        tables = []
        for i in range(n):
            size = 2 if n >= 6 else rng.randint(2, 3)
            if trial % 5 == 1 and rng.randrange(3) == 0:
                size = 1
            if trial % 37 == 0 and i == n - 1:
                size = 0
            rows = []
            for j in range(size):
                if rows and rng.randrange(5) == 0:
                    rows.append(rng.choice(rows))
                elif planted and j == 0:
                    value = witness[edges[i - 1][2]] if i else 1
                    rows.append((0, value, -2, 3))
                else:
                    rows.append(tuple(rng.randint(-2, 2) for _ in range(4)))
            rng.shuffle(rows)
            tables.append(tuple(rows))
        x = col(rng.randrange(n), rng.randrange(4))
        y = col(rng.randrange(n), rng.randrange(4))
        if trial % 11 == 0:
            expr = ("*", ("-", x, y), ("+", x, y))
        elif trial % 11 == 1:
            expr = ("+", ("-", ("*", x, y), ("*", y, x)), -3)
        elif trial % 11 == 2:
            expr = ("*", ("+", x, 1), ("-", x, 1))
        elif trial % 11 == 3:
            expr = rng.choice((-4, 0, 1, LIMIT))
        else:
            # Eleven leaves give at most 54 distributed terms.
            expr = formula(rng, n, rng.randint(1, 11))
        check(tuple(tables), tuple(edges), expr)


def boundary_checks():
    a = ((-LIMIT, 2, 0, 1), (-1, 3, 1, 2), (-1, 3, 1, 2), (LIMIT, 0, 1, 3))
    b = ((4, -1, -1, 2), (-4, -1, 1, 3), (7, 0, 1, -2), (1, LIMIT, 0, 1))
    x, y = col(0, 1), col(1, 0)
    mixed = ("-", ("*", ("+", x, y), ("-", x, y)), ("*", x, x))
    for op in RELATIONS:
        for tables, edge in (
            ((a, b), (0, 0, op, 1)), ((b, a), (0, 1, op, 0)),
            ((a[:1], b), (0, 0, op, 1)), ((a, b[:1]), (0, 0, op, 1)),
            ((a, b[:2]), (0, 0, op, 1)), ((a, ()), (0, 0, op, 1)),
        ):
            for expr in (1, -5, mixed, ("*", x, y), ("+", x, y), ("-", y, y)):
                check(tables, (edge,), expr)

    # Different keys can select the same prefix or suffix.
    child = ((-2, 5, -2, 1), (1, -3, 2, 1), (2, 9, -4, 3))
    parents = ((3, 0, 2, 4), (4, 0, 1, 8))
    check((parents, child), ((0, 0, ">", 0),), 7)
    check((parents, child), ((0, 0, "<", 0),), 7)
    check((parents, child), ((0, 0, ">=", 0),), mixed)
    check((parents, child), ((0, 0, "<=", 0),), mixed)

    # A fixed child can leave nothing, a singleton or multiple choices.
    check((a, b, child[:1]), ((0, 0, "==", 1), (1, 3, "==", 3)), mixed)
    check((a, b, (b[3],)), ((0, 0, "==", 1), (1, 0, "==", 0)), ("+", x, y))
    check((a, b, (b[2],)), ((0, 0, "<", 1), (1, 0, "==", 0)), mixed)

    # Distinct projections exercise cache reuse with no constant monomial.
    factors = [("+", col(i % 4, i // 4), col((i + 1) % 4, 2)) for i in range(6)]
    full = combine("*", factors)
    check((a, b, child, parents), ((0, 0, "!=", 1), (1, 0, ">=", 0),
                                   (0, 2, "<", 0)), full)
    check((a, b, child, parents), ((0, 0, "*", 1), (1, 0, ">=", 0),
                                   (0, 2, "*", 0)), full)
    check((a, b), ((0, 0, "==", 1),), ("-", col(0, 0), col(1, 1)))
    check((a,), (), combine("*", [col(0, 0)] * 48))


def signed_checks():
    # A zero total still leaves a nonzero sum after excluding a single key.
    left = ((0, 1, 0, 0), (0, 2, 0, 0), (1, -2, 1, 0))
    right = ((0, 5, -1, 1), (1, -5, 1, 2))
    check((left, right), ((0, 0, "!=", 0),), col(1, 1), -5)
    check((left, right), ((0, 0, "==", 0),), col(1, 1), 5)
    check((left, right), ((0, 0, ">", 0),), col(1, 1), 5)

    # The child is deliberately unsorted. Each matching prefix or suffix
    # still has to use the actual surviving rows for its own next join.
    thresholds = ((3, -2, 1, 0), (4, 3, -1, 1))
    choices = ((5, -2, 0, 1), (-1, 8, 1, -2), (8, 4, 0, 0))
    repeated = ("*", ("+", col(0, 1), col(0, 2)), col(1, 1))
    for op, other in product(RELATIONS, repeat=2):
        edges = ((0, 0, op, 0), (1, 2, other, 0))
        check((thresholds, choices, left), edges, repeated)
        check((thresholds, choices, left), edges, ("+", repeated, col(2, 1)))


def large_checks():
    n = 16_384
    pair = ((LIMIT, -LIMIT, 1, 2), (-LIMIT, LIMIT, -1, 2))
    rows = pair * (n // 2)
    tables = (rows,) * 8
    edges = tuple((i, 0, "*", 0) for i in range(7))
    # Independent choices reuse the same tuple. The local product is
    # always negative, while each of the two odd moments vanishes.
    expr = ("*", ("+", ("*", col(0, 0), col(0, 1)), col(1, 0)),
            ("-", col(7, 3), col(6, 2)))
    check(tables, edges, expr, -2 * LIMIT**2 * n**8)
    check(tables, edges, combine("*", [col(7, 0)] * 48), LIMIT**48 * n**8)

    # Each positive gap d occurs n-d times on a strict triangular join.
    scale = tuple((i, 0, 0, 0) for i in range(n))
    gap = ("-", col(0, 0), col(1, 0))
    triangle = (n - 1) * n * (n + 1) // 6
    check((scale, scale), ((0, 0, ">", 0),), gap, triangle)
    check((scale, scale), ((0, 0, "<=", 0),), gap, -triangle)

    # The small independent component has equal first and second column
    # sums and zero third column sum. Only a constant offset can survive.
    small = ((3, 4, -1, 0), (1, 0, 1, 0))
    tables = (scale, scale, small)
    edges = ((0, 0, ">", 0), (0, 0, "*", 0))
    cancelling = ("+", ("*", col(0, 0), ("-", col(2, 0), col(2, 1))),
                  ("*", col(1, 0), col(2, 2)))
    check(tables, edges, cancelling, 0)
    check(tables, edges, ("+", cancelling, 3), 3 * n * (n - 1))


if __name__ == "__main__":
    random_checks()
    boundary_checks()
    signed_checks()
    large_checks()
    print("Passed 840 random cases, targeted joins and six analytic bounds.")
