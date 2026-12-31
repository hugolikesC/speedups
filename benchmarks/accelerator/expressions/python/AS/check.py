"""Independent direct checks and large cases with analytic answers."""

import os
import sys
from itertools import product
from math import prod
from operator import add, eq, ge, gt, le, lt, mul, ne, sub
from random import Random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from candidate import solve


REL = {"==": eq, "<": lt, "<=": le, ">": gt, ">=": ge, "!=": ne, "*": None}
ARITH = {"+": add, "-": sub, "*": mul}


def value(node, rows):
    if type(node) is int:
        return node
    op, x, y = node
    if op == "col":
        return rows[x][y]
    return ARITH[op](value(x, rows), value(y, rows))


def direct(tables, edges, group, expr):
    assert prod(map(len, tables)) <= 512
    totals = {}
    for rows in product(*tables):
        for child, (parent, a, op, b) in enumerate(edges, 1):
            test = REL[op]
            if test is not None and not test(rows[parent][a], rows[child][b]):
                break
        else:
            key = rows[0][group]
            count, total = totals.get(key, (0, 0))
            totals[key] = count + 1, total + value(expr, rows)
    return tuple((key, *totals[key]) for key in sorted(totals))


def verify(tables, edges, group, expr, expected=None):
    if expected is None:
        expected = direct(tables, edges, group, expr)
    result = solve(tables, edges, group, expr)
    assert type(result) is tuple
    for triple in result:
        assert type(triple) is tuple and len(triple) == 3
        assert all(type(x) is int for x in triple) and triple[1] > 0
    assert result == expected, (edges, group, expr, expected, result)


def col(i, k):
    return ("col", i, k)


def times(nodes):
    if len(nodes) == 1:
        return nodes[0]
    m = len(nodes) // 2
    return ("*", times(nodes[:m]), times(nodes[m:]))


def orientations():
    # Parent key zero against two smaller keys, two ties and one larger key.
    expected = {"==": 2, "<": 1, "<=": 3, ">": 2, ">=": 4, "!=": 3, "*": 5}
    child = tuple((3, x, -4, x + 2) for x in (0, 2, -2, 0, -1))
    for op, count in expected.items():
        edge = ((0, 2, op, 1),)
        # Sorted unique keys on either side exercise direct bucket indexing.
        ordered = tuple((k, k, k, k - 2) for k in (-1, 0, 1))
        for tables in ((ordered, child), (child, ordered), (ordered, ordered)):
            verify(tables, edge, 0, ("-", col(0, 3), col(1, 3)))
        for copies in (1, 5, 7):
            parent = ((9, 4, 0, -3),) * copies
            verify((parent, child), edge, 0, 1, ((9, copies * count, copies * count),))
            verify((parent, child), edge, 0, ("*", col(0, 3), col(1, 3)))
            other = ((-8, 2, 3, -3), (6, 3, -3, 2), (-8, 0, 1, 3))
            verify((parent + other, child), edge, 0, ("-", col(1, 1), col(0, 2)))


def nested_edges():
    # Exhaust the edge choices on a tree with siblings below the root.
    # The two strict comparisons can retain disjoint sets of parent rows.
    tables = (
        ((0, 1, 4, 3), (1, 5, -3, 0)),
        ((5, 0, 7, -2), (2, 1, -1, 4)),
        ((-1, 0, 0, 3), (4, -3, 1, -2)),
        ((1, 7, -1, 0), (3, 0, 5, 1)),
    )
    weighted = ("*", ("+", col(0, 2), col(1, 3)), ("-", col(2, 3), col(3, 0)))
    expr = ("+", weighted, ("*", col(1, 0), col(1, 2)))
    for a, b, c in product(REL, repeat=3):
        edges = ((0, 0, a, 1), (1, 1, b, 2), (1, 1, c, 3))
        verify(tables, edges, 0, expr)


def expression(rng, n, trial):
    def leaf():
        if rng.randrange(4):
            return col(rng.randrange(n), rng.randrange(4))
        return rng.choice((-1_000_000, -3, -1, 0, 1, 2, 1_000_000))

    def tree(depth):
        if not depth or rng.randrange(5) == 0:
            return leaf()
        return (rng.choice(("+", "-", "*", "*")), tree(depth - 1), tree(depth - 1))

    x = col(n - 1, rng.randrange(4))
    y = col(0, rng.randrange(4))
    mode = trial % 13
    if mode == 0:
        return rng.randint(-99, 99)
    if mode == 1:
        return x
    if mode == 2:
        return ("-", ("*", x, y), ("*", y, x))
    if mode == 3:
        return ("+", times([x, x, x, y]), ("*", x, col(n - 1, 3)))
    if mode == 4:
        return times([("+", x, y), ("-", x, y), ("+", x, x), ("-", 1, y)])
    if mode == 5:
        return ("*", ("-", ("*", -6, x), ("*", 9, col(n - 1, 2))),
                ("+", ("*", 5, y), ("*", -10, col(0, 3))))
    if mode == 6:
        return times([("+", col(i, 1), col(i, 2)) for i in range(min(n, 6))])
    if mode == 7:
        # Up to eight overlapping monomials with signed, unequal weights.
        result = times([rng.choice((-3, 2, 5))] + [leaf() for _ in range(5)])
        for _ in range(rng.randint(1, 7)):
            term = times([rng.choice((-7, 1, 4))] + [leaf() for _ in range(5)])
            result = (rng.choice(("+", "-")), result, term)
        return result
    return tree(3)


def random_case(seed):
    rng = Random(seed)
    n = rng.randint(1, 8)
    edges = []
    tables = []
    for i in range(n):
        # Plant a valid first combination in half the trials.
        first = [rng.randint(-2, 2) for _ in range(4)]
        if i:
            p, a, b = rng.randrange(i), rng.randrange(4), rng.randrange(4)
            op = rng.choice(tuple(REL))
            edges.append((p, a, op, b))
            if seed % 2 and op != "*":
                delta = {"<": 1, ">": -1, "!=": 1}.get(op, 0)
                first[b] = tables[p][0][a] + delta
        rows = [tuple(first)]
        for _ in range(rng.randrange(4 if n < 5 else 2)):
            if rng.randrange(4) == 0:
                rows.append(rng.choice(rows))
            else:
                choices = (-1_000_000, -2, -1, 0, 1, 2, 1_000_000)
                rows.append(tuple(rng.choice(choices) for _ in range(4)))
        tables.append(tuple(rows))
    if seed % 23 == 0:
        tables[rng.randrange(n)] = ()
    return tuple(tables), tuple(edges), rng.randrange(4), expression(rng, n, seed)


def boundary_cases():
    row = ((-1_000_000, 3, 2, -3), (1, 0, 1, -4), (-1_000_000, -3, 0, 4))
    verify((row,), (), 0, times([col(0, 0)] * 48))
    verify((row,), (), 0, col(0, 1), ((-1_000_000, 2, 0), (1, 1, 0)))
    verify((row,), (), 3, 0)
    verify(((),), (), 1, 17)
    deep = col(1, 3)
    for _ in range(31):
        deep = ("-", col(0, 2), deep)
    verify((row, row), ((0, 3, "<=", 3),), 0, deep)
    # Some children survive separately, yet no root row admits both.
    edges = ((0, 0, "==", 0), (0, 0, "==", 0))
    verify((row, row[:1], row[1:2]), edges, 1, -1, ())
    # An independent subtree with disjoint sibling matches has no choices.
    edges = ((0, 0, "*", 0), (1, 0, "==", 0), (1, 0, "==", 0))
    verify((row, row, row[:1], row[1:2]), edges, 0, 1)
    verify((row, row, row[:1], row[1:2]), edges, 1, ("*", col(2, 1), col(3, 3)))
    # In contrast, a zero sum with positive multiplicity must survive.
    verify((row, row, row[:1], row[:1]), edges, 1, col(1, 1))
    # Six independent binary choices in the distributed polynomial.
    tables = (row[:2],) * 6
    edges = tuple(((i - 1) // 2, 0, "!=", 1) for i in range(1, 6))
    verify(tables, edges, 3, times([("-", col(i, 3), col(i, 2)) for i in range(6)]))

    # All three columns coincide only after following two equality edges.
    tables = (row, tuple((0, x, 5, 6) for x in (1, 1, -1_000_000)), row)
    edges = ((0, 0, "==", 1), (1, 1, "==", 0))
    verify(tables, edges, 2, ("-", col(0, 0), col(2, 0)))
    verify(tables, edges, 2, ("*", col(1, 1), col(2, 0)))
    verify((row, tables[1][:1], row), edges, 2, ("+", col(2, 0), col(0, 1)))

    # Exactly 95 nodes and 64 nonconstant local products on one cut. Every
    # product has a different outside factor and therefore needs its own sum.
    data = ((-2, 4, 7, 11), (1, 0, 3, -1), (5, 6, -2, 2))
    edges = ((0, 0, "<=", 0), (1, 0, ">=", 0), (0, 0, "!=", 0))
    pairs = [("+", col(1, k), col(0, k)) for k in range(4)]
    pairs.extend(("-", col(2, k), col(3, k)) for k in range(2))
    verify((data,) * 4, edges, 1, times(pairs + [col(1, 3)] * 36))


def large_counts():
    # Two sign classes, each with 512 physical alternatives at every level.
    table = ((1, 3, 7, 1), (-1, -5, 7, -1)) * 512
    tables = (table,) * 8
    expr = times([col(i, 1) for i in range(8)])
    ways = 512**8
    edges = tuple((i - 1, 0, "==", 3) for i in range(1, 8))
    verify(tables, edges, 0, expr, ((-1, ways, ways * (-5)**8), (1, ways, ways * 3**8)))
    edges = tuple((0, 0, "<=", 3) for _ in range(7))
    verify(tables, edges, 0, expr, (
        (-1, 512 * 1024**7, -5 * 512 * (-1024)**7),
        (1, ways, ways * 3**8),
    ))
    edges = tuple((0, 0, "*", 0) for _ in range(7))
    verify(tables, edges, 2, expr, ((7, 1024**8, (-1024)**8),))
    verify(tables, edges, 2, col(6, 0), ((7, 1024**8, 0),))


if __name__ == "__main__":
    orientations()
    nested_edges()
    boundary_cases()
    for seed in range(768):
        case = random_case(seed)
        verify(*case)
        if seed % 19 == 0:
            tables, edges, group, expr = case
            verify(tuple(t[::-1] for t in tables), edges, group, expr)
    large_counts()
    print("Passed 768 seeded trials, 343 nested edge choices, reversals, boundaries and large counts.")
