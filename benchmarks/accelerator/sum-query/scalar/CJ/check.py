"""Exact comparisons with a direct enumeration of small physical selections."""

from itertools import product
from operator import add, eq, ge, gt, le, lt, mul, ne, sub
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


REL = {"==": eq, "!=": ne, "<": lt, ">": gt, "<=": le, ">=": ge,
       "*": lambda a, b: True}
REVERSE = {"==": "==", "!=": "!=", "<": ">", ">": "<", "<=": ">=", ">=": "<=", "*": "*"}
ARITH = {"+": add, "-": sub, "*": mul}


def col(i, k):
    return "col", i, k


def value(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    return ARITH[op](value(a, rows), value(b, rows))


def exhaustive(tables, edges, expr):
    answer = 0
    for rows in product(*tables):
        for i, (p, a, op, b) in enumerate(edges, start=1):
            if not REL[op](rows[p][a], rows[i][b]):
                break
        else:
            answer += value(expr, rows)
    return answer


def check(tables, edges, expr, known=None):
    expected = exhaustive(tables, edges, expr)
    if known is not None:
        assert expected == known
    result = solve(tables, edges, expr)
    assert type(result) is int and result == expected, (tables, edges, expr, expected, result)
    return result


def swap(expr):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return col(1 - a, b)
    return op, swap(a), swap(b)


def orientations():
    left = ((2, -3, 1, 4), (-1, 0, 2, 2), (2, 1, 5, 4), (0, 4, 0, -1))
    right = ((1, -4, -1, 1), (0, 1, 2, -2), (5, -2, 2, 0),
             (1, 0, 0, 0), (2, 1, 3, -1))
    x, y, z, w = col(0, 1), col(1, 1), col(0, 2), col(1, 3)
    expressions = (
        1, y, ("*", x, y), ("+", x, y),
        ("+", ("*", x, y), ("*", z, w)),
        ("*", ("+", x, z), ("-", y, w)),
        ("+", ("*", ("-", x, ("*", 2, w)), ("+", z, y)), ("*", w, w)),
        ("+", ("*", ("+", x, y), ("-", x, y)), ("*", ("-", z, w), w)),
    )
    pairs = ((left, right), (left[:1], right), (left, right[:1]),
             (left[:2] * 2, right[-1:] * 3), (left[1:3], right),
             (left, (right[0], right[3], right[1])),
             (left[:1] * 3, right[1:3] * 2))
    for op, inverse in REVERSE.items():
        for first, second in pairs:
            for expr in expressions:
                answer = check((first, second), ((0, 0, op, 2),), expr)
                check((second, first), ((0, 2, inverse, 0),), swap(expr), answer)


def corner_cases():
    parents = ((0, 7, 5, 2), (1, 4, 7, 1), (2, -3, 1, 1))
    children = ((0, 3, -1, 4), (0, -3, 0, 3), (1, 0, 2, 5))
    x, y = col(0, 1), col(1, 1)
    check((parents,), (), x, 8)
    check((parents,), (), -7, -21)
    for op in REL:
        for child in children:
            check((parents[:1], (child,)), ((0, 0, op, 0),),
                  ("*", ("-", x, 2), ("+", y, 1)))
    # A zero conditional sum does not cancel a separate count term.
    check((parents, children), ((0, 0, "==", 0),), ("+", ("*", x, y), x), 18)
    # Here the child sum is uniformly one, but the multiplicity varies.
    uneven = children[:2] + ((0, 1, 0, 0), (1, 1, 0, 0), (2, 1, 0, 0))
    check((parents, uneven), ((0, 0, "==", 0),), ("-", ("*", x, y), x), -14)
    # The same physical input in separate slots still gives independent choices.
    check((parents, parents), ((0, 3, "*", 0),), ("*", ("-", x, y), ("-", x, y)))
    for i in range(3):
        tables = (parents, children, parents)
        check(tables[:i] + ((),) + tables[i + 1:],
              ((0, 0, "<=", 0), (1, 0, "!=", 0)), 11, 0)

    # Both children have matches, but never under the same parent.
    tables = (parents, parents, children[:2], children[2:])
    edges = ((0, 2, "*", 0), (1, 0, "==", 0), (1, 0, "==", 0))
    check(tables, edges, ("+", x, col(2, 1)), 0)

    # Six binomials reach the 64-term distribution limit.
    tables = (parents[:2], children, parents[:2], children[:2], parents[:2], children[:2])
    edges = ((0, 0, "==", 0), (1, 0, "<=", 0), (0, 2, "*", 0),
             (3, 0, ">=", 0), (0, 1, "!=", 1))
    expr = 1
    for i in range(6):
        expr = "*", expr, ("+", col(i, 1), col((i + 1) % 6, 3))
    check(tables, edges, expr)

    # A 48-leaf product occupies 95 nodes and uses one field 48 times.
    base = col(0, 0)
    cube = ("*", base, ("*", base, base))
    power = cube
    for _ in range(4):
        power = ("*", power, power)
    check((((-1_000_000, 0, 0, 0), (1, 9, 1, 0)),), (), power, 10**288 + 1)


def randomized(seed):
    rng = Random(seed)
    n = 1 + seed % 8
    tables = []
    for i in range(n):
        size = rng.randint(1, 4 if n < 5 else 3)
        if seed % 5 == 0:
            size = 2
        values = (-2, -1, 0, 0, 1, 2)
        rows = []
        for _ in range(size):
            if rows and rng.randrange(6) == 0:
                rows.append(rows[0])
            else:
                rows.append(tuple(rng.choice(values) for _ in range(4)))
        if seed % 17 == 0:
            rows[0] = (1_000_000, 0, -1_000_000, 0)
        tables.append(tuple(rows))
    if seed % 37 == 1:
        tables[rng.randrange(n)] = ()
    edges = []
    for i in range(1, n):
        p = rng.choice((0, i - 1, rng.randrange(i)))
        op = rng.choice(tuple(REL))
        edges.append((p, rng.randrange(4), op, rng.randrange(4)))

    def draw(depth):
        if depth and rng.randrange(5):
            return rng.choice(("+", "-", "*", "*")), draw(depth - 1), draw(depth - 1)
        if rng.randrange(5):
            return col(rng.randrange(n), rng.randrange(4))
        return rng.choice((-1_000_000, -3, 0, 1, 2, 1_000_000))

    expr = draw(3)
    x = col(rng.randrange(n), rng.randrange(4))
    if seed % 11 == 0:
        expr = ("*", x, x)
    elif seed % 11 == 1:
        expr = ("+", ("-", expr, expr), x)
    elif seed % 11 == 2:
        expr = ("*", ("+", x, 3), expr)
    elif seed % 11 == 3:
        expr = -5
    elif seed % 11 == 4:
        expr = ("-", expr, ("*", x, expr))
    check(tuple(tables), tuple(edges), expr)


def dense(seed):
    # Make a valid witness along every path. Further rows can agree or diverge.
    rng = Random(8192 + seed)
    n = 3 + seed % 4
    edges = []
    tables = []
    for i in range(n):
        key = rng.randint(-3, 3)
        if i:
            p = rng.randrange(i)
            op = rng.choice(tuple(REL))
            a = rng.randrange(4)
            edges.append((p, a, op, 0))
            if op != "*":
                key = tables[p][0][a] + (1 if op in ("!=", "<") else -1 if op == ">" else 0)
        rows = [(key, rng.randint(-5, 5), 1, rng.randint(-3, 3))]
        for _ in range(rng.randint(1, 2)):
            k = rng.choice((key, key + 1, key - 1))
            rows.append((k, rng.randint(-5, 5), rng.randint(-2, 2), rng.randint(-3, 3)))
        tables.append(tuple(rows))

    a, b = col(0, 1), col(0, 2)
    x, y = col(n - 1, 1), col(n - 1, 3)
    z = col(rng.randrange(1, n - 1), rng.randrange(4))
    # Proportional coefficient rows and columns, signs and constant lanes.
    base = ("-", ("*", 6, a), ("*", 4, b))
    pair = ("+", ("*", -3, x), ("+", y, 2))
    cross = ("*", base, pair)
    options = (
        cross,
        ("+", cross, ("*", z, ("+", a, x))),
        ("-", ("*", cross, ("-", z, b)), ("*", a, ("+", x, y))),
        ("*", ("+", x, ("*", -7, a)), ("-", y, ("*", a, z))),
        ("+", ("*", x, ("+", a, b)), ("-", ("*", y, ("-", a, b)), z)),
        ("-", cross, ("*", ("-", z, 2), ("*", x, x))),
    )
    check(tuple(tables), tuple(edges), options[seed % len(options)])


def large_identities():
    n = 4096
    keys = (2, 2, 3, 1, 2, -5, 0, 2)
    tables = tuple(((key, i + 1, -3, 1),) * n for i, key in enumerate(keys))
    edges = ((0, 0, "==", 0), (0, 0, "<", 0), (0, 0, ">", 0), (1, 0, "<=", 0),
             (3, 0, "!=", 0), (0, 0, "*", 0), (0, 0, ">=", 0))
    expr = ("+", ("*", ("+", col(1, 1), col(2, 1)), ("-", col(5, 1), col(7, 1))),
            ("*", col(6, 1), ("+", col(3, 1), 10)))
    actual = solve(tables, edges, expr)
    assert type(actual) is int and actual == 88 * n**8
    ascending = tuple((i, i, -i, 0) for i in range(n))
    descending = tuple(reversed(ascending))
    difference = ("-", col(0, 1), col(1, 1))
    actual = solve((ascending, descending), ((0, 0, ">=", 0),), difference)
    assert type(actual) is int and actual == n * (n - 1) * (n + 1) // 6


def main():
    orientations()
    corner_cases()
    for seed in range(1200):
        randomized(seed)
    for seed in range(252):
        dense(seed)
    large_identities()
    print("Both orientations, corner cases, 1200 random trees, 252 witness trees and two large identities passed")


if __name__ == "__main__":
    main()
