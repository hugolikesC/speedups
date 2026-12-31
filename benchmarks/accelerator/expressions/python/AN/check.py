"""Direct checks on tiny trees and hand calculations on large products."""

from itertools import product
from math import prod
import operator
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


COMPARE = {
    "==": operator.eq, "!=": operator.ne, "<": operator.lt,
    "<=": operator.le, ">": operator.gt, ">=": operator.ge,
}
ARITHMETIC = {"+": operator.add, "-": operator.sub, "*": operator.mul}
OPS = (*COMPARE, "*")


def evaluate(expr, choice):
    if type(expr) is int:
        return expr
    op, x, y = expr
    if op == "col":
        return choice[x][y]
    return ARITHMETIC[op](evaluate(x, choice), evaluate(y, choice))


def brute(tables, edges, group, expr):
    assert prod(max(1, len(table)) for table in tables) <= 4096
    terms = {}
    for choice in product(*tables):
        for i, (p, a, op, b) in enumerate(edges, 1):
            if op != "*" and not COMPARE[op](choice[p][a], choice[i][b]):
                break
        else:
            terms.setdefault(choice[0][group], []).append(evaluate(expr, choice))
    return tuple((key, len(xs), sum(xs)) for key, xs in sorted(terms.items()))


def check(tables, edges, group, expr, expected=None):
    if expected is None:
        expected = brute(tables, edges, group, expr)
    answer = solve(tables, edges, group, expr)
    assert type(answer) is tuple
    assert all(type(row) is tuple and len(row) == 3 for row in answer)
    assert all(type(x) is int for row in answer for x in row)
    assert all(row[1] > 0 for row in answer)
    assert answer == expected, (answer, expected, edges, group, expr)


def directions():
    # Compare parent field 1 with child field 2. Input order hides the ties.
    parents = tuple((0, k, 4, 7) for k in (3, 1, 2))
    children = tuple((8, 6, k, 9) for k in (2, 3, 1, 2))
    answers = {
        "<": ((1, 3, 7), (2, 1, 3)),
        "<=": ((1, 4, 8), (2, 3, 7), (3, 1, 3)),
        ">": ((2, 1, 1), (3, 3, 5)),
        ">=": ((1, 1, 1), (2, 3, 5), (3, 4, 8)),
        "==": ((1, 1, 1), (2, 2, 4), (3, 1, 3)),
        "!=": ((1, 3, 7), (2, 2, 4), (3, 3, 5)),
        "*": ((1, 4, 8), (2, 4, 8), (3, 4, 8)),
    }
    for op, answer in answers.items():
        check((parents, children), ((0, 1, op, 2),), 1, ("col", 1, 2), answer)
        check((parents, ()), ((0, 1, op, 2),), 1, -3, ())
        check(((), children), ((0, 1, op, 2),), 1, 11, ())


def examples():
    rows = ((2, 3, -5, -1), (-2, -3, -5, -1), (2, 3, -5, -1))
    x, y = ("col", 0, 0), ("col", 0, 1)
    check((rows,), (), 3, ("*", x, y), ((-1, 3, 18),))
    check((rows,), (), 3, ("*", x, x), ((-1, 3, 12),))
    check((rows,), (), 2, ("-", x, x), ((-5, 3, 0),))
    check((rows, rows), ((0, 2, "*", 0),), 3, -7, ((-1, 9, -63),))
    check((rows, rows), ((0, 2, "!=", 2),), 3, 100, ())

    # Descendants remove a feasible-looking parent. The surviving order edge
    # reverses a list of rows with a further dependent equality branch.
    roots = ((-1, 0, 1, 3), (3, 1, 0, 2), (6, 1, 0, 1))
    branch = ((7, 9, 0, 2), (1, 4, 3, 1), (5, 3, 1, 7), (0, 4, 0, 0))
    leaf = ((3, -2, 4, 0), (4, 1, 0, 9), (8, -3, 1, 1))
    tables = (roots, branch, leaf, leaf)
    edges = ((0, 0, "<", 0), (0, 1, "!=", 0), (1, 1, "==", 0))
    expr = ("*", ("-", ("col", 1, 3), ("col", 0, 0)),
            ("+", ("col", 3, 2), ("col", 2, 1)))
    check(tables, edges, 3, expr)
    check(tuple(t[::-1] for t in tables), edges, 3, expr)

    # Sixty-four terms with repeated projections and an unused table.
    pair = ((-2, 5, -4, 9), (3, 7, 1, 8))
    edges = tuple(((i - 1) // 2, 0, op, 0) for i, op in enumerate(
        ("<=", "!=", "==", "*", ">=", "<=", "*"), 1))
    expr = 1
    for i in range(6):
        expr = ("*", expr, ("+", ("col", i, 1), ("col", i, 2)))
    check((pair,) * 8, edges, 3, expr)


def routes():
    # A repeated opening gives a poor picture of the later comparison keys.
    parents = tuple((i % 6, k, i - 22, 3) for i, k in enumerate(
        (0,) * 35 + tuple(range(-24, 25))))
    children = tuple((k, -k, 2 * k + 1, 19) for k in (9, 0, -10, 10, 0, -9))
    expr = ("*", ("-", ("col", 0, 2), ("col", 1, 2)),
            ("+", ("col", 0, 1), ("col", 1, 0)))
    for op in OPS:
        check((parents, children), ((0, 1, op, 0),), 0, expr)
        check((parents[::-1], children[::-1]), ((0, 1, op, 0),), 0, expr)

    # A single live row per key, in a different order from the parents.
    a = ((2, 1, 0, 7), (1, -2, 0, 1), (3, 0, -5, 7))
    b = ((3, 5, 0, 2), (1, 5, 3, 6), (8, 5, -2, 2), (2, 1, 6, 1))
    c = ((4, 0, 2, 1), (4, 0, 6, -1), (7, 1, 2, 0), (1, 0, 1, 2))
    for first in (a, a + a[::-1]):
        check((first, b, c), ((0, 0, "==", 0), (1, 3, "==", 2)), 3, expr)
        check((first, b), ((0, 0, "!=", 2),), 3, expr)


def components():
    # The first edge becomes unconditional after eliminating the orphan 9.
    # The remaining comparison still constrains two rows within that component.
    root = ((7, -4, 1, -3), (7, 4, 1, 5), (7, 0, 2, 6))
    band = ((7, -3, 2, 0), (7, 1, -2, 1), (9, 0, 8, 7))
    gates = ((2, 3, 7, 8), (0, 4, 9, 6), (-4, -3, 2, 3))
    signs = ((1, 2, 0, 0), (-1, -2, 0, 0))
    other = ((4, 0, 0, 1), (5, 0, 1, 0))
    tables = (root, band, gates, signs, other)
    edges = ((0, 0, "==", 0), (1, 1, "<", 0), (1, 2, "*", 0), (3, 0, "!=", 0))
    x = ("col", 0, 3)
    check(tables, edges, 2, ("*", x, ("col", 3, 0)), ((1, 24, 0), (2, 12, 0)))
    check(tables, edges, 2, ("+", ("*", x, ("col", 1, 1)),
                             ("*", x, ("col", 2, 1))))

    # A maximal degree in the last byte of the last table.
    power = ("col", 7, 3)
    for _ in range(4):
        power = ("*", power, power)
    expr = ("*", power, ("*", power, power))
    pair = ((1, 2, 3, 1000000), (-1, 2, 3, -1000000))
    check((pair,) * 8, ((0, 1, "*", 3),) * 7, 0, expr)


def random_trees():
    for seed in range(560):
        rng = Random(seed)
        n = 1 + seed % 7
        tables, edges = [], []
        pool = (-1000000, -2, -1, 0, 1, 2, 1000000) if seed % 3 else (-1, 0, 1)
        for i in range(n):
            if i:
                parent = rng.choice((0, i - 1, rng.randrange(i)))
                a, b, op = rng.randrange(4), rng.randrange(4), rng.choice(OPS)
                edges.append((parent, a, op, b))
            rows = []
            for j in range(rng.randrange(1, 4)):
                if j and rng.randrange(4) == 0:
                    rows.append(rng.choice(rows))
                    continue
                row = [rng.choice(pool) for _ in range(4)]
                if not j and seed % 2:
                    # Guarantee at least one complete selection on these seeds.
                    row = [rng.randrange(-3, 4) for _ in range(4)]
                    if i and op != "*":
                        shift = 1 if op in ("<", "!=") else -1 if op == ">" else 0
                        row[b] = tables[parent][0][a] + shift
                rows.append(tuple(row))
            tables.append(rows)
        if seed % 23 == 0:
            tables[rng.randrange(n)] = []
        for rows in tables:
            rng.shuffle(rows)

        def tree(depth):
            if not depth or rng.randrange(5) == 0:
                if rng.randrange(4) == 0:
                    return rng.choice(pool)
                return "col", rng.randrange(n), rng.randrange(4)
            return rng.choice(("+", "-", "*", "*")), tree(depth - 1), tree(depth - 1)

        expr = tree(3)
        if seed % 11 == 0:
            expr = ("-", expr, expr)
        elif seed % 13 == 0:
            col = ("col", rng.randrange(n), rng.randrange(4))
            expr = ("*", expr, ("*", col, col))
        check(tuple(map(tuple, tables)), tuple(edges), rng.randrange(4), expr)


def huge():
    # Each root row sees either all 512 rows or only the upper 256 rows
    # in each of its seven children. The first group cancels exactly.
    table = ((0, 1, 0, 0), (1, -1, 0, 0)) * 256
    edges = ((0, 0, "<=", 0),) * 7
    check((table,) * 8, edges, 0, ("col", 1, 1),
          ((0, 1 << 71, 0), (1, 1 << 64, -(1 << 64))))

    tables = tuple(((i, 7, -1000000, 2),) * 512 for i in range(8))
    edges = ((0, 1, "==", 1), (0, 0, "<", 0), (1, 0, "<=", 0),
             (1, 0, "!=", 0), (2, 1, ">=", 1), (2, 1, ">", 0), (3, 2, "*", 3))
    expr = ("*", ("col", 0, 2), ("*", ("col", 4, 2), ("col", 7, 2)))
    check(tables, edges, 1, expr, ((7, 1 << 72, -(10**18) * (1 << 72)),))


if __name__ == "__main__":
    directions()
    examples()
    routes()
    components()
    random_trees()
    huge()
    print("Orientation, examples, 560 seeded trees and two large products passed")
