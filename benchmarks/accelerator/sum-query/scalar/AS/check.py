"""Independent row enumeration, orientation tests and analytic large sums."""

import sys
from itertools import product
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


REVERSE = {"==": "==", "!=": "!=", "<": ">", ">": "<", "<=": ">=", ">=": "<=", "*": "*"}


def matches(x, op, y):
    if op == "*":
        return True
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
    assert op == ">="
    return x >= y


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    x, y = evaluate(a, rows), evaluate(b, rows)
    if op == "*":
        return x * y
    if op == "+":
        return x + y
    assert op == "-"
    return x - y


def oracle(tables, edges, expr):
    assert prod(map(len, tables)) <= 512
    total = 0
    for rows in product(*tables):
        if all(matches(rows[p][a], op, rows[i][b])
               for i, (p, a, op, b) in enumerate(edges, 1)):
            total += evaluate(expr, rows)
    return total


def verify(tables, edges, expr, expected=None):
    if expected is None:
        expected = oracle(tables, edges, expr)
    actual = solve(tables, edges, expr)
    assert type(actual) is int and actual == expected, (edges, expr, actual, expected)
    return actual


def col(i, k):
    return ("col", i, k)


def multiply(nodes):
    if len(nodes) == 1:
        return nodes[0]
    m = len(nodes) // 2
    return ("*", multiply(nodes[:m]), multiply(nodes[m:]))


def orientations():
    shapes = (
        ((-2, 1, 1, 3, 5), (1, 1, 2)),
        ((0, 1, 2, 3), (-8, 1, 1, 3, 9, 10)),
        ((0, 0, 0), (3, 3)),
        ((0,), (-2, 0, 1)),
        ((2, 2), (-5, 4, 5)),
        ((2, 3, 4), (1, 9)),
        ((0, -2, 3), (6, 8, 7)),
        ((-2, 0, -2), (0, 1, -2)),
        ((-4, -1, 1, 3), (0, 0, 2, 2, 1)),
    )
    for xs, ys in shapes:
        a = tuple((x, i - 2, 2 * i, 7 - i) for i, x in enumerate(xs))
        b = tuple((5 - i, i + 1, y, (-1)**i) for i, y in enumerate(ys))
        for op, reverse in REVERSE.items():
            answers = []
            for left, right, i, j, edge in (
                (a, b, 0, 1, (0, 0, op, 2)), (b, a, 1, 0, (0, 2, reverse, 0))
            ):
                u, v = col(i, 1), col(j, 3)
                first = ("-", ("*", -6, u), ("*", 12, col(i, 2)))
                second = ("+", ("*", 5, v), ("*", -15, col(j, 0)))
                exprs = (-3, ("*", u, v), ("*", first, second),
                         ("*", ("+", u, v), ("-", u, v)), ("-", col(i, 0), col(j, 2)))
                answers.append([verify((left, right), (edge,), expr) for expr in exprs])
            assert answers[0] == answers[1]


def shared_keys():
    # Two children compete for the same parent rank order. Choosing the
    # relation independently also tests equality mixed with a sorted index.
    left = ((2, -1, 2, 3), (-1, 7, 1, 0), (2, 5, 6, 2), (5, 1, 0, 0))
    right = tuple((x, i - 4, 3 - i, 8) for i, x in enumerate((0, 2, -1, 5, 2, 6)))
    third = tuple((x, i + 1, 1, 0) for i, x in enumerate((-1, 2, 5, -1, 7)))
    expr = ("*", ("-", col(0, 1), col(1, 1)), ("+", col(2, 1), 2))
    for a, b in product(REVERSE, repeat=2):
        edges = ((0, 0, a, 0), (0, 0, b, 0))
        verify((left, right, third), edges, expr)
        verify((left, right, third), edges, ("*", col(1, 1), col(2, 1)))
        verify((left, right, third), edges, 1)


def random_case(rng, trial):
    n = rng.randint(1, 8)
    tables, edges = [], []
    for i in range(n):
        row = [rng.randint(-6, 6) for _ in range(4)]
        if i:
            parent, a, b = rng.randrange(i), rng.randrange(4), rng.randrange(4)
            op = rng.choice(tuple(REVERSE)) if trial % 11 else "*"
            edges.append((parent, a, op, b))
            if trial % 4 and op != "*":
                # Plant a surviving assignment before shuffling.
                row[b] = tables[parent][0][a] + {"<": 1, ">": -1, "!=": 2}.get(op, 0)
        rows = [tuple(row)]
        for _ in range(rng.randrange(4 if n <= 4 else 2)):
            if rng.randrange(4) == 0:
                rows.append(rng.choice(rows))
            else:
                values = (-1_000_000, -5, -1, 0, 1, 5, 1_000_000)
                rows.append(tuple(rng.choice(values) for _ in range(4)))
        tables.append(rows)
    for rows in tables:
        rng.shuffle(rows)
    if trial % 37 == 0:
        tables[rng.randrange(n)] = []

    def tree(depth):
        if not depth or rng.randrange(7) == 0:
            if rng.randrange(4):
                return col(rng.randrange(n), rng.randrange(4))
            return rng.choice((-1_000_000, -3, -1, 0, 1, 2, 1_000_000))
        return (rng.choice(("*", "*", "+", "-")), tree(depth - 1), tree(depth - 1))

    x, y = col(0, rng.randrange(4)), col(n - 1, rng.randrange(4))
    mode = trial % 13
    if mode == 0:
        expr = rng.randint(-20, 20)
    elif mode == 1:
        expr = y
    elif mode == 2:
        expr = ("-", ("*", x, y), ("*", y, x))
    elif mode == 3:
        expr = ("+", multiply([x, x, x, y]), multiply([x, col(0, 1)]))
    elif mode == 4:
        expr = multiply([("-", col(i, 1), col(i, 2)) for i in range(min(6, n))])
    elif mode == 5:
        expr = ("+", ("*", x, tree(2)), ("*", ("-", 1, y), tree(2)))
    else:
        expr = tree(3)
    return tuple(map(tuple, tables)), tuple(edges), expr


def boundaries():
    rows = ((-1_000_000, 7, 2, 0), (3, -5, 0, 3), (4, 7, -1, 5))
    power = multiply([col(0, 0)] * 22)
    for _ in range(26):
        power = ("*", power, col(0, 0))
    verify((rows,), (), power)
    verify(((),), (), -4)
    # Distinct products on both sides of the middle cut.
    pairs = [("+", col(1, k), col(0, k)) for k in range(4)]
    pairs.extend(("-", col(2, k), col(3, k)) for k in range(2))
    edges = ((0, 0, "<=", 0), (1, 0, "!=", 0), (0, 0, ">=", 0))
    verify((rows,) * 4, edges, multiply(pairs + [col(1, 1)] * 36))
    # Six independent choices between two tables give 64 distinct
    # projections at the inner edge, including squaring two fields.
    dense = ((1, 2, 3, 4), (2, 3, 4, 5), (3, 4, 5, 6), (4, 5, 6, 7))
    choices = [("+", col(0, k), col(2, k)) for k in range(4)]
    for k in range(2):
        choices.append(("-", multiply([col(0, k)] * 2), multiply([col(2, k)] * 2)))
    verify((dense,) * 3, ((0, 0, "<", 0), (1, 0, ">=", 0)), multiply(choices))
    # A zero child sum can coexist with a nonzero term using its count.
    pair = ((3, 1, 0, 0), (-3, 1, 0, 0))
    verify((rows, pair), ((0, 0, "*", 0),), ("+", col(1, 0), 2), 12)
    verify((rows, pair), ((0, 1, ">", 1),), ("+", col(1, 0), 2), 8)
    # Equal keys at one parent give opposite child weights. Both matches
    # still count toward the term that only reads the parent's second field.
    parent = ((1, 5, 0, 0), (2, 7, 0, 0), (9, 100, 0, 0))
    child = ((1, 3, 0, 0), (1, -3, 0, 0), (2, 4, 0, 0))
    verify((parent, child), ((0, 0, "==", 0),), ("+", col(0, 1), col(1, 1)), 21)
    # The same cancellation one level before the final contraction.
    verify((parent, parent, child), ((0, 0, "==", 0), (1, 0, "==", 0)),
           ("+", col(1, 1), col(2, 1)), 21)
    # Samples at the first, middle and last position cannot prove constancy.
    almost = ((1, 0, 0, 0), (8, 0, 0, 0)) + ((1, 0, 0, 0),) * 3
    verify((almost, parent), ((0, 0, "!=", 0),), ("*", col(0, 0), col(1, 1)))
    verify((almost,), (), ("*", col(0, 0), col(0, 0)), 68)
    # Siblings can each match some rows while sharing no parent.
    edges = ((0, 0, "==", 0), (0, 0, "==", 0))
    verify((rows, rows[:1], rows[1:]), edges, -5, 0)


def analytic():
    # Eight tables at the input bound. Each sign has exactly 8192 copies.
    copies = 8192
    rows = ((1, 2, 3, 5), (-1, -5, 1, 7)) * copies
    tables = (rows,) * 8
    expr = multiply([col(i, 1) for i in range(8)])
    free = tuple((i, 0, "*", 0) for i in range(7))
    verify(tables, free, expr, (-3 * copies)**8)
    verify(tables, free, 1, 2**112)
    verify(tables, free, col(5, 1), (-3 * copies) * (2 * copies)**7)
    equal = tuple((i, 0, "==", 0) for i in range(7))
    verify(tables, equal, expr, copies**8 * (2**8 + (-5)**8))
    # Sum squared distances over all pairs i < j in a consecutive range.
    n = 4096
    ordered = tuple((i, i, 0, 0) for i in range(n))
    gap = ("-", col(1, 1), col(0, 1))
    verify((ordered, ordered), ((0, 0, "<", 0),), ("*", gap, gap), n*n*(n*n-1)//12)


if __name__ == "__main__":
    orientations()
    shared_keys()
    boundaries()
    rng = Random(28283)
    for trial in range(960):
        verify(*random_case(rng, trial))
    analytic()
    print("Passed 960 seeded trees, both orientations, all 49 sibling relation pairs,"
          " edge cases and analytic sums.")
