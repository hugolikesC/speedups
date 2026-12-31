"""Independent direct enumeration and closed-form checks for scalar joins."""

from itertools import product
from math import prod
import operator
import os
from random import Random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from candidate import solve


REL = {"==": operator.eq, "!=": operator.ne, "<": operator.lt, "<=": operator.le,
       ">": operator.gt, ">=": operator.ge, "*": lambda first, second: True}
FLIP = {"==": "==", "!=": "!=", "<": ">", "<=": ">=", ">": "<", ">=": "<=", "*": "*"}


def literal(expr, selection):
    if type(expr) is int:
        return expr
    op, x, y = expr
    if op == "col":
        return selection[x][y]
    x, y = literal(x, selection), literal(y, selection)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def size(expr):
    if type(expr) is int or expr[0] == "col":
        return 1, 1, 1
    op, x, y = expr
    a, da, ta = size(x)
    b, db, tb = size(y)
    return 1 + a + b, 1 + max(da, db), ta * tb if op == "*" else ta + tb


def oracle(tables, edges, expr):
    assert prod(map(len, tables)) <= 4096
    total = 0
    for chosen in product(*tables):
        for i, (p, a, op, b) in enumerate(edges, 1):
            if not REL[op](chosen[p][a], chosen[i][b]):
                break
        else:
            total += literal(expr, chosen)
    return total


def check(tables, edges, expr, expected=None):
    nodes, depth, terms = size(expr)
    assert nodes <= 95 and depth <= 32 and terms <= 64
    if expected is None:
        expected = oracle(tables, edges, expr)
    result = solve(tables, edges, expr)
    assert type(result) is int
    assert result == expected, (result, expected, edges, expr, tuple(map(len, tables)))


def orientation():
    # The value 2 meets two tied rows with different signs. Neither
    # multiplicity nor the strict boundary can be inferred from the sum.
    expected = {"==": -1, "!=": 7, "<": 5, "<=": 4, ">": 2, ">=": 1, "*": 6}
    for a, b in product(range(4), repeat=2):
        root = tuple(2 if j == a else -9 for j in range(4))
        left = (root, root)
        right = tuple(tuple(k if j == b else v for j in range(4))
                      for k, v in ((1, 2), (2, 3), (4, 5), (2, -4)))
        for op, amount in expected.items():
            for reverse in (False, True):
                if reverse:
                    tables = (right, left)
                    edges = ((0, b, FLIP[op], a),)
                    expr = ("col", 0, (b + 1) % 4)
                else:
                    tables = (left, right)
                    edges = ((0, a, op, b),)
                    expr = ("col", 1, (b + 1) % 4)
                assert oracle(tables, edges, expr) == amount * 2
                check(tables, edges, expr)
                check(tables, edges, -3)


def moments():
    left = ((1, 3, -2, 11), (1, -2, 3, 5), (2, 1, -3, 2))
    right = ((1, 4, -5, 0), (1, -4, 5, 1), (2, 0, 2, 0))
    third = ((2, -8, -1, 3), (1, 4, 3, -2), (3, 8, 0, -5))
    x, y = ("col", 0, 1), ("col", 1, 1)
    join = ((0, 0, "==", 0),)
    check((left, right), join, ("*", x, y), 0)
    check((left, right), join, ("+", x, ("+", y, ("*", y, y))), 67)
    check((left, right), join, ("-", ("*", y, x), ("*", x, y)), 0)
    check((left, right), join, ("-", ("col", 0, 0), ("col", 1, 0)), 0)
    check((left, ()), join, 12, 0)
    check((left, right), ((0, 0, ">", 0),), ("*", x, ("*", y, y)))
    check((left,), (), ("-", ("*", x, x), -1), 17)
    check((left,), (), ("*", 2, -7), -42)
    check((left[:1], right[-1:]), join, 17, 0)
    check((left[:1], right[:1]), join, ("-", x, y), -1)

    # One child joins on its parent's outgoing key, another on a varying
    # column. Shared row products can have different key powers.
    z, w, k = ("col", 2, 3), ("col", 3, 1), ("col", 1, 0)
    formula = ("+", ("*", ("+", ("*", k, k), k), ("*", z, y)),
               ("-", ("*", w, y), ("*", x, z)))
    for op in REL:
        for nested in REL:
            links = ((0, 0, op, 0), (1, 0, nested, 0), (1, 2, ">=", 2))
            check((left, right, third, left), links, formula)
            check((left, right, third, left), links, ("*", y, z))

    # Repeated parent keys, then a tail with fresh cut points.
    wide = ((2, -7, 8, 1),) * 64 + tuple((i, i, i - 7, 0) for i in range(-16, 16))
    for op in REL:
        edge = ((0, 0, op, 0),)
        check((wide, third), edge, ("+", x, ("*", k, y)))
        check((wide, third), edge, -8)

    # Complete cancellation in an independent component can erase just
    # one term while a squared column from that same component survives.
    edges = ((0, 0, "*", 0), (1, 0, "*", 0), (2, 1, "<", 1))
    check((left, right, third, left), edges, ("+", ("*", y, y), ("*", y, z)))
    check((left, right, third, left), edges, ("*", x, y), 0)
    check((left, right, third, left), edges, 11)


def reductions():
    a = ((2, 3, 9, -1), (2, -1, -4, 2), (2, 5, -2, 3))
    b = ((1, 3, -2, 4), (2, 1, 2, 3), (2, 5, 4, 0), (3, -9, -1, 1))
    c = ((2, -7, 0, 1), (3, 9, 1, 0), (4, -1, 2, 3))
    x, y, z = ("col", 0, 1), ("col", 1, 1), ("col", 2, 1)
    formula = ("*", ("+", x, y), ("-", z, ("col", 1, 0)))
    for op in REL:
        # A single varying table in each position. Test both directions
        # of the filter and a fixed edge between the remaining tables.
        for subset in ((a, b[1:2], c[:1]), (a[:1], b, c[:1]), (a[:1], b[1:2], c)):
            check(subset, ((0, 0, op, 0), (1, 0, FLIP[op], 0)), formula)
            check(subset, ((0, 0, op, 0), (0, 0, "==", 0)), -6)
        # The parent field is uniform, yet its payload is not.
        check((a, b, c), ((0, 0, op, 0), (1, 0, "<=", 0)), formula)
        check((a, b, c), ((0, 0, op, 0), (1, 2, "!=", 2)), formula)
        check((a, b), ((0, 0, op, 0),), x)
    # For key 2, the first child contributes two choices and a sum of 6.
    # The second child still matters to other terms if only part cancels.
    edges = ((0, 0, "==", 0), (0, 3, "<", 0))
    erased = ("*", ("-", y, 3), ("+", x, z))
    check((a, b, c), edges, erased, 0)
    check((a, b, c), edges, ("+", erased, ("*", z, x)))
    # Two equalities identify columns through a fixed descendant. Two
    # conflicting leaves force an empty join despite other varying tables.
    edges = ((0, 0, "==", 0), (1, 0, "==", 0), (0, 0, "==", 0))
    check((a, b, c[:1], c[1:2]), edges, formula, 0)
    check((a, b, c[:1], c[:1]), edges, formula)


def limits():
    a = ((1, 4, -3, -1_000_000), (2, 5, 3, 999_999))
    x = ("col", 7, 3)
    powers = [x]
    for _ in range(5):
        powers.append(("*", powers[-1], powers[-1]))
    expr = ("*", powers[5], powers[4])
    assert size(expr)[0] == 95
    check((a,) * 8, tuple((i, 3, "==", 3) for i in range(7)), expr)
    check((a,) * 8, tuple((i, 0, "*", 0) for i in range(7)), expr)
    full = 1
    for i in range(6):
        full = ("*", full, ("+", ("col", i, 1), ("col", 7 - i, 2)))
    assert size(full)[2] == 64
    edges = ((0, 0, "<=", 0), (0, 1, "==", 1), (1, 3, ">=", 3),
             (0, 2, "*", 1), (4, 0, "!=", 0), (1, 1, ">", 2), (6, 0, "<", 1))
    check((a,) * 8, edges, full)
    deep = x
    for i in range(31):
        deep = ("-", i, deep)
    check((a,) * 8, edges, deep)


def random_case(seed):
    rng = Random(87601 + seed)
    n = rng.randint(1, 8)
    tables, edges, anchors = [], [], []
    keys = (-1_000_000, -5, -1, 0, 0, 1, 3, 1_000_000)
    adjustment = {"<": 1, "<=": 0, ">": -1, ">=": 0, "==": 0, "!=": 1}
    empty_at = rng.randrange(n) if seed % 29 == 0 else -1
    for i in range(n):
        row = [rng.randint(-3, 3) for _ in range(4)]
        if i:
            p = rng.randrange(i)
            a = edges[p - 1][3] if p and rng.randrange(2) else rng.randrange(4)
            b = rng.randrange(4)
            op = "*" if seed % 10 == 0 else rng.choice(tuple(REL))
            edges.append((p, a, op, b))
            if op != "*":
                row[b] = anchors[p][a] + adjustment[op]
        anchors.append(tuple(row))
        count = rng.randint(1 if seed % 4 else 2, 3 if n <= 7 else 2)
        sample = [tuple(row)] if seed % 3 else []
        while len(sample) < count:
            if sample and rng.randrange(4) == 0:
                sample.append(rng.choice(sample))
            else:
                sample.append(tuple(rng.choice(keys) for _ in range(4)))
        rng.shuffle(sample)
        tables.append(() if i == empty_at else tuple(sample))

    def formula(depth):
        if not depth or rng.randrange(7) == 0:
            if rng.randrange(5) == 0:
                return rng.choice(keys)
            return "col", rng.randrange(n), rng.randrange(4)
        a = formula(depth - 1)
        b = a if rng.randrange(4) == 0 else formula(depth - 1)
        return rng.choice(("+", "-", "*", "*")), a, b

    expr = formula(3)
    if seed % 13 == 0:
        expr = rng.choice(keys)
    elif seed % 13 == 1:
        expr = ("-", expr, expr)
    elif seed % 13 == 2:
        expr = ("col", rng.randrange(n), rng.randrange(4))
    check(tuple(tables), tuple(edges), expr)


def expanded_cases():
    # Different monomials can share exactly the same child projections.
    # Keep a feasible anchor at each level while varying sibling fanout.
    rng = Random(99109)
    for _ in range(64):
        tables, edges = [], []
        for i in range(6):
            first = [rng.randint(-4, 4) for _ in range(4)]
            if i:
                p, a, b = rng.randrange(i), rng.randrange(4), rng.randrange(4)
                op = rng.choice(tuple(REL))
                edges.append((p, a, op, b))
                if op != "*":
                    diff = 1 if op in ("<", "!=") else -1 if op == ">" else 0
                    first[b] = tables[p][0][a] + diff
            second = list(first)
            second[rng.randrange(4)] = rng.randint(-4, 4)
            tables.append((tuple(first), tuple(second)))
        expr = 1
        for i in range(6):
            a = ("col", i, rng.randrange(4))
            b = ("col", rng.randrange(6), rng.randrange(4))
            expr = ("*", expr, (rng.choice(("+", "-")), a, b))
        check(tuple(tables), tuple(edges), expr)


def closed_forms():
    # Eight independent choices. The unweighted count exceeds 64 bits.
    n = 512
    block = tuple((i, 1, -7, 5) for i in range(n))
    edges = tuple((i, 0, "*", 0) for i in range(7))
    check((block,) * 8, edges, -5, -5 * n**8)
    expr = ("-", ("col", 0, 0), ("col", 0, 1))
    for i in range(1, 8):
        expr = ("*", expr, ("col", i, 0))
    s = n * (n - 1) // 2
    check((block,) * 8, edges, expr, (s - n) * s**7)
    # Each of two disjoint keys allows n**8 physical selections.
    block = ((0, -2, 4, 1), (1, 5, 3, 4)) * n
    edges = tuple((i, 0, "==", 0) for i in range(7))
    expr = ("*", ("col", 7, 1), ("col", 2, 2))
    check((block,) * 8, edges, expr, (-8 + 15) * n**8)


if __name__ == "__main__":
    orientation()
    moments()
    reductions()
    limits()
    for seed in range(1536):
        random_case(seed)
    expanded_cases()
    closed_forms()
    print("Both orientations, boundary formulas, 1600 seeded trees and three closed forms passed")
