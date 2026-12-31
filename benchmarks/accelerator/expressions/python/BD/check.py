"""Direct tests of grouped arithmetic and parent-to-child comparisons."""

import operator
import os
import sys
from itertools import product
from math import prod
from random import Random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from candidate import solve


RELATIONS = {
    "==": operator.eq, "<": operator.lt, "<=": operator.le,
    ">": operator.gt, ">=": operator.ge, "!=": operator.ne,
    "*": lambda x, y: True,
}
OPS = tuple(RELATIONS)


def value(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    x, y = value(a, rows), value(b, rows)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def exhaustive(tables, edges, group, expr):
    assert prod(map(len, tables)) <= 4096
    counts, totals = {}, {}
    for rows in product(*tables):
        if all(RELATIONS[op](rows[p][a], rows[i][b])
               for i, (p, a, op, b) in enumerate(edges, 1)):
            key = rows[0][group]
            counts[key] = counts.get(key, 0) + 1
            totals[key] = totals.get(key, 0) + value(expr, rows)
    return tuple((k, counts[k], totals[k]) for k in sorted(counts))


def verify(tables, edges, group, expr, expected=None):
    if expected is None:
        expected = exhaustive(tables, edges, group, expr)
    actual = solve(tables, edges, group, expr)
    assert type(actual) is tuple
    for triple in actual:
        assert type(triple) is tuple and len(triple) == 3
        assert all(type(x) is int for x in triple) and triple[1] > 0
    assert actual == expected, (tables, edges, group, expr, actual, expected)


def orientation():
    # Each parent sees the child keys 1, 2, 2, 3. Equal rows cancel in sum.
    expected = {"==": (2, 0), "!=": (2, 80), "<": (1, 70), "<=": (3, 70),
                ">": (1, 10), ">=": (3, 10), "*": (4, 80)}
    for a, b in product(range(4), repeat=2):
        parent = tuple(2 if j == a else 11 for j in range(4))
        other = tuple(7 if j == (a + 2) % 4 else x for j, x in enumerate(parent))
        child = tuple(tuple(k if j == b else w for j in range(4))
                      for k, w in ((3, 70), (2, 20), (1, 10), (2, -20)))
        expr = ("col", 1, (b + 1) % 4)
        for op, (n, total) in expected.items():
            # Fix the child instead to exercise filtering in the reverse direction.
            verify((child, (parent, parent)), ((0, b, op, a),), b,
                   ("col", 0, (b + 1) % 4))
            for group in (a, (a + 1) % 4):
                for rows in ((parent, parent), (parent, other)):
                    verify((rows, child), ((0, a, op, b),), group, expr,
                           ((parent[group], 2 * n, 2 * total),))

    # Force both choices of sorted domain, including empty cuts and ties.
    keys = (-1_000_000, -4, -1, 0, 2, 4, 6, 1_000_000)
    wide = tuple((k, 0, i, -k) for i, k in enumerate(keys))
    narrow = ((-4, 0, 3, 4), (-4, 0, 9, 4), (2, 0, 5, -2))
    expr = ("*", ("-", ("col", 0, 2), ("col", 1, 2)), ("col", 1, 3))
    for tables in ((wide, narrow), (narrow, wide), (wide, wide)):
        for op in OPS:
            for group in (0, 1):
                verify(tables, ((0, 0, op, 0),), group, expr)


def examples():
    rows = ((-2, 5, 1, 0), (3, 4, -1, 0), (-2, 5, 1, 0))
    x, y = ("col", 0, 0), ("col", 0, 1)
    verify((rows,), (), 3, ("*", x, y), ((0, 3, -8),))
    verify((rows,), (), 0, ("-", ("*", x, y), ("*", y, x)),
           ((-2, 2, 0), (3, 1, 0)))
    verify(((),), (), 0, 1, ())
    verify((rows, ()), ((0, 1, "*", 3),), 2, -4, ())
    verify((rows, rows[:1]), ((0, 3, "!=", 3),), 0, x, ())
    verify((rows, rows), ((0, 3, ">", 3),), 3, y, ())
    verify((rows, rows, rows), ((0, 1, "*", 0), (1, 3, "<", 3)), 2, -6, ())
    # A late singleton restricts a parent, which then fixes its siblings.
    verify((rows, rows, rows[1:2]), ((0, 0, "==", 0), (0, 0, "==", 0)),
           1, ("*", ("col", 1, 0), ("col", 2, 1)), ((4, 1, 12),))

    # A group power can arrive via an equality chain. The group at zero
    # must retain its multiplicity even when the sum vanishes.
    keyed = rows + ((0, 3, 1, 0), (0, 9, -2, 0))
    links = ((0, 0, "==", 0), (1, 0, "==", 0))
    root_key = ("col", 2, 0)
    keyed_expr = ("*", ("+", ("*", x, root_key), root_key),
                  ("-", y, ("col", 2, 2)))
    verify((keyed,) * 3, links, 0, keyed_expr)
    verify((keyed,) * 3, links, 0, ("+", keyed_expr, y))
    nested = root_key
    for j in range(31):
        nested = ("-", j, nested)
    verify((keyed,) * 3, links, 0, nested)

    # A disconnected subtree still filters rows, even for a constant formula.
    links = ((0, 0, "*", 2), (1, 0, "<", 0), (2, 1, "*", 2))
    verify((rows,) * 4, links, 0, -7, ((-2, 12, -84), (3, 6, -42)))
    verify((rows,) * 4, links, 1,
           ("*", ("+", x, ("col", 2, 2)), ("-", ("col", 3, 1), ("col", 1, 1))))

    # Full degree in the last field and partial powers used in larger products.
    edge = ((0, 1, 2, -1_000_000), (0, 1, 2, 999_999))
    links = tuple((0, 0, "*", 0) for _ in range(7))
    z = ("col", 7, 3)
    powers = [z]
    for _ in range(5):
        powers.append(("*", powers[-1], powers[-1]))
    verify((edge,) * 8, links, 0, ("*", powers[5], powers[4]))
    links = tuple((i, 3, "==", 3) for i in range(7))
    verify((edge,) * 8, links, 3, ("*", powers[5], powers[4]))
    verify((edge,), (), 0, ("+", ("*", x, y), ("*", y, ("*", y, y))))

    # Six binomials produce exactly 64 terms before collecting coefficients.
    expr = 1
    for i in range(6):
        expr = ("*", expr, ("+", ("col", i, 0), ("col", i, 2)))
    links = ((0, 0, "<=", 0), (0, 3, "==", 3), (0, 0, "!=", 1),
             (1, 0, "*", 0), (4, 0, ">=", 0))
    verify((rows,) * 6, links, 0, expr)


def large_counts():
    # Every edge holds for every choice. No enumeration on this input.
    block = ((2, -3, 7, 2),) * 512
    tables = (block,) * 8
    edges = ((0, 0, "==", 3), (1, 1, "<", 0), (1, 3, "<=", 3),
             (3, 2, ">", 3), (2, 0, ">=", 3), (3, 0, "!=", 2), (5, 1, "*", 1))
    expr = ("*", ("-", ("col", 4, 2), ("col", 1, 1)),
            ("*", ("col", 6, 1), ("col", 7, 3)))
    count = 512**8
    verify(tables, edges, 3, expr, ((2, count, -60 * count),))
    verify(tables, edges, 1, 0, ((-3, count, 0),))
    # Two key classes survive independently. Every table is nonconstant.
    block = ((0, 5, -1, 0), (1, 9, 2, 1)) * 512
    links = tuple((i, 0, "==", 0) for i in range(7))
    expr = ("*", ("col", 3, 2), ("col", 7, 1))
    verify((block,) * 8, links, 0, expr, ((0, count, -5 * count), (1, count, 18 * count)))


def random_case(seed):
    rng = Random(seed)
    n = rng.randint(1, 8)
    group = rng.randrange(4)
    fields = (-1_000_000, -2, -1, 0, 0, 1, 2, 1_000_000)
    edges, tables, anchors = [], [], []
    empty = rng.randrange(n) if seed % 19 == 0 else -1
    for i in range(n):
        anchor = [rng.randint(-3, 3) for _ in range(4)]
        if i:
            p = rng.randrange(i)
            a = group if rng.randrange(3) == 0 else rng.randrange(4)
            b = rng.randrange(4)
            op = OPS[(seed + i) % len(OPS)] if i == 1 else rng.choice(OPS)
            edges.append((p, a, op, b))
            if op != "*":
                delta = {"==": 0, "!=": 1, "<": 1, "<=": 0, ">": -1, ">=": 0}[op]
                anchor[b] = anchors[p][a] + delta
        anchors.append(tuple(anchor))
        rows = [tuple(anchor)] if seed % 3 != 0 else []
        goal = rng.randint(2 if seed % 5 == 0 else 1, 2 if n > 6 else 3)
        while len(rows) < goal:
            if rows and rng.randrange(4) == 0:
                rows.append(rng.choice(rows))
            else:
                rows.append(tuple(rng.choice(fields) for _ in range(4)))
        rng.shuffle(rows)
        tables.append(() if i == empty else tuple(rows))

    def expression(depth):
        if not depth or rng.randrange(8) == 0:
            if rng.randrange(5) == 0:
                return rng.choice(fields)
            return "col", rng.randrange(n), rng.randrange(4)
        x = expression(depth - 1)
        y = x if rng.randrange(5) == 0 else expression(depth - 1)
        return rng.choice(("+", "-", "*", "*")), x, y

    expr = expression(3)
    if seed % 13 == 0:
        expr = ("-", expr, expr)
    elif seed % 13 == 1:
        expr = rng.choice(fields)
    elif seed % 13 == 2:
        expr = ("col", rng.randrange(n), rng.randrange(4))
    verify(tuple(tables), tuple(edges), group, expr)


if __name__ == "__main__":
    orientation()
    examples()
    large_counts()
    for seed in range(1024):
        random_case(seed)
    print("Orientation, hand examples, large counts and 1024 random cases passed")
