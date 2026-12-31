"""Independent tiny Cartesian checks and exact large identities."""

import os
import sys
from itertools import product
from math import prod
from operator import eq, ge, gt, le, lt, ne
from random import Random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from candidate import solve


OPS = ("==", "<", "<=", ">", ">=", "!=", "*")
PREDICATES = {"==": eq, "<": lt, "<=": le, ">": gt, ">=": ge, "!=": ne}


def value(expr, selected):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return selected[a][b]
    x, y = value(a, selected), value(b, selected)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def brute(tables, edges, group, expr):
    assert prod(max(1, len(t)) for t in tables) <= 4096
    result = {}
    for rows in product(*tables):
        for i, (p, a, op, b) in enumerate(edges, 1):
            if op != "*" and not PREDICATES[op](rows[p][a], rows[i][b]):
                break
        else:
            label = rows[0][group]
            count, total = result.get(label, (0, 0))
            result[label] = count + 1, total + value(expr, rows)
    return tuple((k, *result[k]) for k in sorted(result))


def check(tables, edges, group, expr):
    expected = brute(tables, edges, group, expr)
    actual = solve(tables, edges, group, expr)
    assert type(actual) is tuple
    assert all(type(row) is tuple and len(row) == 3 and all(type(x) is int for x in row)
               for row in actual)
    assert actual == expected, (tables, edges, group, expr, actual, expected)
    return actual


def orientation():
    parent = ((12, -1, 0, 42),)
    child = ((3, 11, 8, 1), (0, 4, 7, 2), (-2, -7, 0, 3), (0, 5, 6, 4))
    answers = ((2, 9), (1, 11), (3, 20), (1, -7), (3, 2), (2, 4), (4, 13))
    for op, pair in zip(OPS, answers):
        edge = ((0, 2, op, 0),)
        for group in (0, 2):
            got = check((parent, child), edge, group, ("col", 1, 1))
            assert got == ((parent[0][group], *pair),)

        # Frequent prefix values followed by previously unseen boundaries.
        many = parent * 70 + tuple((i % 4, 7, i, -3) for i in range(-6, 9))
        varying = tuple((i, 1, 2*i, 2) for i in range(-40, 41))
        for roots in (many, varying):
            for group in (0, 2):
                check((roots, child), edge, group, 0)
                check((roots, child), edge, group, ("col", 0, 3))
                check((roots, child), edge, group,
                      ("*", ("col", 0, 2), ("-", ("col", 1, 1), ("col", 1, 0))))


def hand_checks():
    x, y = ("col", 0, 0), ("col", 1, 2)
    a = ((-3, 0, 9, 1), (3, 0, 9, 1), (5, -4, 0, 2), (5, -4, 0, 2))
    b = ((-7, 1, 0, 0), (1, 2, -4, 0), (2, 2, -4, 0))
    edge = ((0, 1, "==", 2),)
    assert check((a,), (), 1, x) == ((-4, 2, 10), (0, 2, 0))
    assert check((a,), (), 1, 0) == ((-4, 2, 0), (0, 2, 0))
    assert check((a, b), edge, 1, ("-", ("col", 0, 1), y)) == ((-4, 4, 0), (0, 2, 0))
    assert check(((), b), edge, 1, 8) == ()
    assert check((a, ()), edge, 1, x) == ()
    assert check((a, b), ((0, 0, "==", 2),), 3, 1) == ()
    check((a, b), edge, 3, ("*", x, x))
    check((a, b), edge, 3, ("-", ("*", x, y), ("*", y, x)))
    check((a, b), ((0, 2, "*", 1),), 3, -19)

    # Six binomials have 64 terms before collecting repeated columns.
    expr = ("+", x, y)
    for _ in range(5):
        expr = ("*", expr, ("+", x, y))
    check((a, b), edge, 1, expr)
    check((a, b), ((0, 3, "*", 0),), 1, expr)
    powers = ("*", x, x)
    for _ in range(4):
        powers = ("*", powers, powers)
    check((a, b), edge, 0, powers)

    # An unconstrained choice can itself require several dependent rows.
    extra = ((4, 3, 0, 0), (1, 1, 2, 8))
    tree = ((0, 1, "*", 3), (1, 1, "<=", 1), (0, 1, "==", 2))
    mixed = ("-", ("*", ("+", x, y), ("col", 2, 0)), ("col", 3, 1))
    check((a, b, extra, b), tree, 1, mixed)


def projection_checks():
    roots = ((2, -3, 7, 8), (1, 4, 6, -2), (9, 4, 5, -2))
    middle = ((3, 2, -3, 5), (-1, 5, 4, 0), (2, 2, 4, 3))
    leaves = ((-3, 0, 0, 0), (4, 9, 0, 1), (4, 2, -3, 6))
    chain = ((0, 1, "==", 2), (1, 2, "==", 0))
    # Equality is transitive. The original fields differ on unmatched rows.
    x, y, z = ("col", 0, 1), ("col", 1, 1), ("col", 2, 0)
    diff = ("-", ("*", x, y), ("*", y, z))
    assert check((roots, middle, leaves), chain, 1, diff) == ((-3, 1, 0), (4, 8, 0))
    check((roots, middle, leaves), chain, 3, ("*", ("+", x, z), y))
    # Two singleton children require distinct values of one parent field.
    conflict = ((0, 1, "==", 2), (0, 1, "==", 0))
    assert check((roots, middle[:1], leaves[1:2]), conflict, 0, x) == ()
    # These raw columns align exactly with the distinct child keys.
    check((roots[:2], middle), chain[:1], 0, y)
    # Different scalar factors multiplying the same varying column cancel.
    independent = ((0, 1, "*", 2), (0, 2, "*", 1))
    both = ((0, -2, 0, 0), (0, 1, 0, 0))
    other = ((1, 0, 0, 0), (-2, 0, 0, 0))
    cancel = ("-", ("*", x, y), ("*", x, z))
    assert check((roots, both, other), independent, 1, cancel) == ((-3, 4, 0), (4, 8, 0))
    # One different row outside the prefix prevents a false constant result.
    rare = ((2, 0, 0, 0),) * 70 + ((2, 1, 0, 0),) + ((2, 0, 0, 0),) * 70
    check((rare, ((1, 0, 1, 0), (1, 1, 3, 0))), ((0, 1, "==", 1),), 0, ("col", 1, 2))

    # All 64 terms here use distinct combinations of fields.
    rows = ((3, -1, 0, 2), (1, 4, 1, 2), (-2, -3, 2, 1))
    edges = ((0, 2, "<=", 2), (0, 3, "!=", 2), (1, 2, "==", 2),
             (1, 3, "*", 3), (4, 2, "<", 3))
    expr = ("+", ("col", 0, 0), ("col", 0, 1))
    for i in range(1, 6):
        expr = ("*", expr, ("+", ("col", i, 0), ("col", i, 1)))
    check((rows,) * 6, edges, 0, expr)


def draw_expr(rng, ntables, depth):
    if not depth or rng.randrange(5) == 0:
        if rng.randrange(4) == 0:
            return rng.choice((-1_000_000, -5, 0, 1, 4, 1_000_000)), 1
        return ("col", rng.randrange(ntables), rng.randrange(4)), 1
    a, ca = draw_expr(rng, ntables, depth - 1)
    b, cb = (a, ca) if rng.randrange(7) == 0 else draw_expr(rng, ntables, depth - 1)
    op = rng.choice(("+", "-", "*", "*"))
    return (op, a, b), ca * cb if op == "*" else ca + cb


def random_case(seed):
    rng = Random(seed)
    size = rng.randint(1, 6)
    group = rng.randrange(4)
    anchors = [[rng.randrange(-3, 4) for _ in range(4)] for _ in range(size)]
    edges = []
    for i in range(1, size):
        p, a, b = rng.randrange(i), rng.randrange(4), rng.randrange(4)
        op = OPS[(seed + i) % 7]
        edges.append((p, a, op, b))
        if seed % 4 != 0:
            # Include a valid path through the entire tree in most cases.
            delta = {"<": 1, ">": -1, "!=": 2}.get(op, 0)
            anchors[i][b] = anchors[p][a] + delta

    tables = []
    for i, anchor in enumerate(anchors):
        rows = [tuple(anchor)]
        for _ in range(rng.randrange(3)):
            if rng.randrange(4) == 0:
                rows.append(rows[0])
            else:
                rows.append(tuple(rng.choice((-1_000_000, -2, -1, 0, 0, 1, 3, 1_000_000))
                                  for _ in range(4)))
        rng.shuffle(rows)
        if seed % 29 == 0 and i == seed % size:
            rows.clear()
        tables.append(tuple(rows))
    while True:
        expr, terms = draw_expr(rng, size, rng.randrange(1, 6))
        if terms <= 64:
            return tuple(tables), tuple(edges), group, expr


def large_identities():
    n = 1024
    m = 1_000_000
    rows = ((-m, 0, 0, -3),) * n
    tables = (rows,) * 8
    edges = (
        (0, 1, "==", 2), (0, 3, "<", 1), (1, 2, "<=", 1), (1, 1, ">", 3),
        (2, 2, ">=", 2), (2, 3, "!=", 1), (3, 3, "*", 0),
    )
    expr = ("*", ("+", ("col", 4, 0), ("col", 7, 3)),
            ("-", ("col", 6, 0), ("col", 3, 2)))
    assert solve(tables, edges, 3, expr) == ((-3, n**8, n**8 * m * (m + 3)),)
    free = tuple((i, 3, "*", 3) for i in range(7))
    balanced = ((1, 2, -1, 7), (-1, 2, -1, 7)) * (n // 2)
    assert solve((rows,) * 7 + (balanced,), free, 1, ("col", 7, 0)) == ((0, n**8, 0),)
    assert solve(tables, free, 3, -m) == ((-3, n**8, -m * n**8),)

    # Sum all positive differences j-i, multiplied by six free row choices.
    increasing = tuple((i, 0, 0, 0) for i in range(n))
    strict = ((0, 0, "<", 0),) + free[1:]
    difference = ("-", ("col", 1, 0), ("col", 0, 0))
    expected_count = n * (n - 1) // 2 * n**6
    expected_sum = n * (n**2 - 1) // 6 * n**6
    assert solve((increasing,) * 8, strict, 1, difference) == ((0, expected_count, expected_sum),)


if __name__ == "__main__":
    orientation()
    hand_checks()
    projection_checks()
    for seed in range(768):
        check(*random_case(seed))
    large_identities()
    print("All orientation, hand, 768 seeded and large identity checks passed")
