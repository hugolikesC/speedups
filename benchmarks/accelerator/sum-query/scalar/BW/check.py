"""Differential checks against explicit selections of physical rows."""

from itertools import product
from operator import add, eq, ge, gt, le, lt, mul, ne, sub
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


TEST = {"==": eq, "!=": ne, ">": gt, ">=": ge, "<": lt, "<=": le}
ARITH = {"+": add, "-": sub, "*": mul}


def evaluate(term, rows):
    if type(term) is int:
        return term
    op, a, b = term
    if op == "col":
        return rows[a][b]
    return ARITH[op](evaluate(a, rows), evaluate(b, rows))


def exhaustive(tables, edges, expr):
    result = 0
    for rows in product(*tables):
        for child, (parent, a, op, b) in enumerate(edges, 1):
            if op != "*" and not TEST[op](rows[parent][a], rows[child][b]):
                break
        else:
            result += evaluate(expr, rows)
    return result


def check(tables, edges, expr, hand=None):
    expected = exhaustive(tables, edges, expr)
    if hand is not None:
        assert expected == hand
    actual = solve(tables, edges, expr)
    assert type(actual) is int and actual == expected, (tables, edges, expr, actual, expected)
    return actual


def col(table, field):
    return ("col", table, field)


def balanced(op, terms):
    if len(terms) == 1:
        return terms[0]
    mid = len(terms) // 2
    return (op, balanced(op, terms[:mid]), balanced(op, terms[mid:]))


def mirror_cases():
    a = ((7, -1, 2, 4), (2, 0, -3, 0), (9, 4, -1, 2))
    b = ((-1, 2, 0, -2), (3, -1, 9, -2), (4, 2, 1, -7), (0, -3, 1, 0))
    a += a[:1]
    b += b[-1:]
    reverse = {"==": "==", "!=": "!=", ">": "<", "<": ">", ">=": "<=", "<=": ">=", "*": "*"}

    def formula(i, j):
        x = col(i, 2)
        y = col(j, 3)
        return ("+", ("*", ("-", x, y), ("+", x, 3)), ("*", col(i, 1), col(j, 0)))

    for op, flipped in reverse.items():
        for expr, other in ((1, 1), (col(1, 3), col(0, 3)),
                            (formula(0, 1), formula(1, 0))):
            answer = check((a, b), ((0, 1, op, 0),), expr)
            check((b, a), ((0, 0, flipped, 1),), other, answer)


def fixed_cases():
    a = ((0, 2, 1, 0), (1, -3, 2, 1))
    b = ((0, 5, 2, 0), (1, -5, 2, 1))
    equal = ((0, 0, "==", 0),)
    x, y = col(0, 1), col(1, 1)
    check((a, b), equal, ("*", x, y), 25)
    check((a, b), ((0, 0, "*", 0),), ("*", x, y), 0)
    check((a, b), equal, ("-", col(0, 0), col(1, 0)), 0)
    check((a, b, a), equal + ((1, 0, "==", 0),), ("-", col(2, 0), col(0, 0)), 0)
    check((a, (), b), equal + ((0, 1, "!=", 3),), 7, 0)
    check((a,), (), ("-", ("*", x, x), ("*", x, x)), 0)
    check((a, b), ((0, 0, "<", 1),), ("-", x, ("*", x, x)))
    cancel = ((0, 3, -1, 0), (0, -3, 1, 0))
    check((a, cancel), equal, ("+", ("*", x, y), x), 4)
    check((a, cancel), equal, ("*", x, y), 0)
    check((a, cancel), ((0, 0, "==", 1),), ("+", x, y), 0)
    check((a, cancel), ((0, 3, "<", 0),), ("+", x, y), 0)
    check((cancel, cancel), ((0, 0, "!=", 0),), ("+", x, y), 0)

    # Every projection and sibling product can recur out of order.
    edges = ((0, 0, "<=", 0), (0, 3, "==", 3), (2, 0, ">=", 0),
             (1, 0, "!=", 0), (0, 0, "*", 1), (5, 1, "<", 2), (2, 2, ">", 3))
    poly = balanced("*", [("+", col(i, 1), col(i, 2)) for i in range(6)])
    check((a, b, a, b, b, b, a, a), edges, poly)
    check((a, b, a, b, b, b, a, a), edges,
          balanced("+", [col(i, 1) for i in (1, 2, 4, 0, 5, 7, 3, 6)]))

    # Both terms share a nonconstant independent projection. Its high bits
    # must never become field indices on the root. An unused table triples it.
    c = ((0, 4, 0, 1), (0, -2, 1, 1))
    common = ("*", col(1, 1), col(3, 2))
    expr = ("*", common, ("+", x, col(0, 2)))
    edges = ((0, 0, "*", 0), (1, 0, "*", 1), (1, 0, "==", 0))
    check((a, c, (a[0],) * 3, b), edges, expr, 24)
    check((a, cancel, (a[0],) * 3, b), edges, expr, 0)


def reuse_cases():
    # The same branch powers are used, interrupted and reused under
    # different root powers. One key in the second table sums to zero.
    tables = (
        ((1, 3, 4, 0), (-1, 2, 0, 7), (1, -2, 5, 2), (0, 1, 4, 4)),
        ((-1, -7, 3, 0), (0, 0, -3, 1), (-1, 7, 3, 0), (1, 5, 2, 7)),
        ((0, -3, 1, 0), (0, -3, 1, 0), (1, 4, 0, 3), (-1, 5, 1, 0)),
        ((3, 1, 2, 0), (-2, 9, 1, 5), (2, -3, 0, 1)),
    )
    r, x, y, z = (col(i, 1) for i in range(4))
    q = col(0, 2)
    xy = ("*", x, y)
    terms = [x, y, ("*", r, x), xy, z, ("*", r, y), ("*", q, xy), -3,
             ("*", r, z), ("*", x, z), r, q, ("*", ("*", x, x), z)]
    expr = balanced("+", terms)
    for left, right in product((*TEST, "*"), repeat=2):
        edges = ((0, 0, left, 0), (0, 0, right, 0), (1, 2, "<=", 0))
        check(tables, edges, expr)


def uniform_cases():
    # Different labels can give one common cut. Equal cuts at the ends
    # alone say nothing about the middle row on an unsorted parent table.
    roots = ((0, 3, 2, 0), (1, -2, 9, 0), (0, 4, 0, 0))
    mixed = (roots[0], (7, -2, 9, 0), roots[2])
    branches = ((3, -2, 0, 1), (-2, 3, 0, 0), (-2, -3, 0, 0),
                (4, 6, 0, 1), (3, 8, 0, 0))
    leaves = ((0, 7, 0, 3), (1, -3, 4, 0), (1, -3, 2, 0))
    expr = ("-", ("*", col(0, 1), ("+", col(1, 1), col(2, 1))),
            ("+", col(1, 3), 3))
    for parent in (roots, mixed):
        for relation in TEST:
            edges = ((0, 0, relation, 0), (1, 3, "==", 0))
            check((parent, branches, leaves), edges, expr)
    for relation in ("==", "!="):
        edges = ((0, 3, relation, 2), (1, 3, "==", 0))
        check((roots, branches, leaves), edges, expr)


def random_expr(rng, n, number):
    def factor():
        if rng.randrange(5) == 0:
            return rng.randint(-3, 3)
        return col(rng.randrange(n), rng.randrange(4))

    def term():
        first = factor()
        items = [first]
        for _ in range(rng.randrange(4)):
            items.append(first if rng.randrange(3) == 0 else factor())
        return balanced("*", items)

    def polynomial():
        result = term()
        for _ in range(rng.randrange(4)):
            result = (rng.choice(("+", "-")), result, term())
        return result

    if number % 11 == 0:
        return rng.choice((-5, 0, 1, 7))
    if number % 7 == 0:
        v = term()
        return ("+", ("-", v, v), factor())
    if number % 4 == 0:
        return term()
    if number % 3 == 0:
        return ("*", polynomial(), polynomial())
    return polynomial()


def random_cases():
    rng = Random(60271)
    ops = ("*", "==", "!=", ">", ">=", "<", "<=")
    for number in range(720):
        n = 1 + number % 8
        tables = []
        for j in range(n):
            size = rng.randint(1, 4 if n < 6 else 2)
            if number % 23 == 0 and j == 0:
                size = 0
            rows = []
            for _ in range(size):
                if rows and rng.randrange(4) == 0:
                    rows.append(rng.choice(rows))
                else:
                    rows.append(tuple(rng.randint(-3, 3) for _ in range(4)))
            tables.append(tuple(rows))
        edges = []
        for i in range(1, n):
            parent = (0, i - 1, rng.randrange(i))[number % 3]
            edges.append((parent, rng.randrange(4), rng.choice(ops), rng.randrange(4)))
        check(tuple(tables), tuple(edges), random_expr(rng, n, number))


def large_bound():
    n = 16384
    m = 1_000_000
    rows = ((-m, m, 3, 0),) * n
    tables = (rows,) * 8
    edges = tuple((i // 2, 2, "*", 3) for i in range(1, 8))
    expr = balanced("*", [col(0, 0)] * 47 + [col(7, 1)])
    answer = solve(tables, edges, expr)
    assert type(answer) is int and answer == -(m ** 48) * n ** 8

    # A connected tree with two physical row types. Every key ties.
    rows = ((7, 3, 4, 1), (7, -3, 8, 2)) * 256
    ops = ("==", ">=", "<=", "==", "<=", ">=", "==")
    edges = tuple((i // 2, 0, op, 0) for i, op in enumerate(ops))
    expr = ("+", ("*", col(1, 2), col(6, 2)), ("*", col(4, 1), col(4, 1)))
    answer = solve((rows,) * 8, edges, expr)
    assert type(answer) is int and answer == (6 * 6 + 9) * len(rows) ** 8

    # All 48 powers collapse onto the same equality representative.
    rows = ((-m, 0, 1, 2), (-m, 0, 1, 2), (m, 0, 2, 3))
    edges = tuple((i, 0, "==", 0) for i in range(7))
    expr = balanced("*", [col(i % 8, 0) for i in range(48)])
    check((rows,) * 8, edges, expr, (2 ** 8 + 1) * m ** 48)


if __name__ == "__main__":
    mirror_cases()
    fixed_cases()
    reuse_cases()
    uniform_cases()
    random_cases()
    large_bound()
    print("Passed mirrored and fixed cases, 49 reuse cases, 14 cut checks, 720 trees and two bounds.")
