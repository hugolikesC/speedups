"""Exhaustive tiny checks and closed forms for the scalar contractor."""

from itertools import product
from math import prod
import operator
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


TEST = {
    "==": operator.eq, "!=": operator.ne, "<": operator.lt, ">": operator.gt,
    "<=": operator.le, ">=": operator.ge, "*": lambda a, b: True,
}
OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def field(i, k):
    return "col", i, k


def value(node, selected):
    if type(node) is int:
        return node
    op, a, b = node
    if op == "col":
        return selected[a][b]
    return OPS[op](value(a, selected), value(b, selected))


def exhaustive(tables, edges, expr):
    assert prod(len(t) for t in tables) <= 1024
    result = 0
    for selection in product(*tables):
        for i, (parent, left, relation, right) in enumerate(edges, 1):
            if not TEST[relation](selection[parent][left], selection[i][right]):
                break
        else:
            result += value(expr, selection)
    return result


def verify(tables, edges, expr, expected):
    actual = solve(tables, edges, expr)
    assert type(actual) is int and actual == expected, (actual, expected)


def tiny(tables, edges, expr, known=None):
    expected = exhaustive(tables, edges, expr)
    if known is not None:
        assert expected == known, (expected, known)
    verify(tables, edges, expr, expected)


def orientations():
    # Each input order must preserve the same physical pairings.
    left = ((3, -2, 6, -3), (3, 1, 1, 4), (9, 1, -2, 2))
    right = ((-2, 7, 0, 1), (9, 3, 0, -1), (1, 8, 3, 2), (1, 8, 3, 2))
    for op, other in (("==", "=="), ("!=", "!="), ("<", ">"), ("<=", ">="),
                      (">", "<"), (">=", "<="), ("*", "*")):
        for xs in (left[:1], left, left * 2):
            for ys in (right[:1], right):
                for i in range(4):
                    for j in range(4):
                        expr = ("*", field(0, i), field(1, j))
                        flipped = ("*", field(1, i), field(0, j))
                        expected = exhaustive((xs, ys), ((0, 1, op, 0),), expr)
                        verify((xs, ys), ((0, 1, op, 0),), expr, expected)
                        tiny((ys, xs), ((0, 0, other, 1),), flipped, expected)
                mixed = ("-", ("*", field(0, 3), field(1, 2)),
                         ("+", field(0, 2), field(1, 3)))
                tiny((xs, ys), ((0, 1, op, 0),), mixed)
                tiny((xs, ys), ((0, 1, op, 0),), -5)


def seeded(seed):
    rng = Random(9000 + seed)
    n = seed % 8 + 1
    edges = []
    tables = []
    for i in range(n):
        start = [rng.randint(-5, 5) for _ in range(4)]
        if i:
            p = rng.randrange(i)
            op = rng.choice(tuple(TEST))
            a, b = rng.randrange(4), rng.randrange(4)
            edges.append((p, a, op, b))
            if seed % 5 and op != "*":
                # Keep one legal path without constraining the other rows.
                delta = {"<": 1, "<=": 0, ">": -1, ">=": 0, "!=": -1, "==": 0}
                start[b] = tables[p][0][a] + delta[op]
        length = rng.randint(2, 3) if n <= 6 else 2
        if seed % 3 == 0 and rng.randrange(2):
            length = 1
        rows = [tuple(start)]
        while len(rows) < length:
            if rng.randrange(4) == 0:
                rows.append(rng.choice(rows))
            else:
                rows.append(tuple(rng.choice((-1_000_000, -2, -1, 0, 1, 2, 1_000_000))
                                  for _ in range(4)))
        rng.shuffle(rows)
        tables.append(tuple(rows))
    if seed % 29 == 0:
        tables[rng.randrange(n)] = ()

    def atom():
        if rng.randrange(5) == 0:
            return rng.choice((-1_000_000, -1, 0, 1, 37, 1_000_000))
        return field(rng.randrange(n), rng.randrange(4))

    def draw(depth):
        if not depth or rng.randrange(5) == 0:
            return atom()
        return rng.choice(("+", "-", "*", "*")), draw(depth - 1), draw(depth - 1)

    x = field(rng.randrange(n), rng.randrange(4))
    y = field(n - 1, 3)
    term = draw(3)
    mode = seed % 11
    if mode == 0:
        expr = rng.choice((0, -61, 2, 1_000_000))
    elif mode == 1:
        expr = ("*", x, x)
    elif mode == 2:
        expr = ("-", ("*", term, y), ("*", y, term))
    elif mode == 3:
        expr = ("*", ("-", term, x), ("+", x, y))
    elif mode == 4:
        expr = ("-", ("*", term, x), ("*", term, y))
    elif mode == 5:
        expr = y
    elif mode == 6:
        expr = ("+", term, 7)
        for j in range(n):
            expr = ("-", ("*", expr, field(j, 0)), field(j, 3))
    else:
        expr = term
    return tuple(tables), tuple(edges), expr


def identities():
    # Filtering from the single last row must propagate across both edges.
    a = ((0, 6, 7, 4), (1, 2, 3, 0), (2, -3, 0, 0))
    b = ((1, 5, 2, 7), (2, 8, 1, 1))
    c = ((2, 7, 0, 0),)
    chain = ((0, 0, "<", 0), (1, 0, "<", 0))
    tiny((a, b, c), chain, ("*", field(0, 1), field(1, 1)), 30)
    tiny((a, b, c), ((0, 0, ">", 0), (1, 0, "==", 0)), 9, 0)
    for index in range(3):
        parts = [a, b, c]
        parts[index] = ()
        tiny(tuple(parts), chain, 1, 0)

    # Siblings have matches in isolation but need different parent rows.
    tiny((a, b, b), ((0, 0, "<", 0), (0, 0, ">", 0)), -21, 0)
    # Equal-key signed cancellation kills one moment but leaves another.
    pairs = ((1, 3, 4, 0), (1, -3, -4, 0), (2, 2, 1, 0), (2, 2, -1, 0))
    expr = ("+", ("*", field(1, 1), field(1, 2)), field(1, 1))
    tiny((a, pairs), ((0, 0, "==", 0),), expr, 28)

    # Two free rows cancel only the terms that reference their signed field.
    signed = ((5, 0, 0, 0), (-5, 0, 0, 0))
    formula = ("+", ("*", field(1, 0), field(2, 1)), field(0, 1))
    tiny((a, signed, b), ((0, 2, "*", 0), (0, 0, "==", 0)), formula, -2)

    # Reversing an equality chain must preserve both key identity and
    # physical multiplicity. The difference vanishes even with repeated keys.
    transitive = ((0, 0, "==", 0), (1, 0, "==", 0))
    diff = ("-", field(0, 0), field(2, 0))
    tiny((a, b, b * 2), transitive, ("+", 5, ("*", diff, field(1, 1))), 20)

    # Maximum node count, then maximum depth, with high powers of signed data.
    parts = [field(0, k % 4) for k in range(48)]
    while len(parts) > 1:
        reduced = [("*", x, y) for x, y in zip(parts[::2], parts[1::2])]
        if len(parts) % 2:
            reduced.append(parts[-1])
        parts = reduced
    tiny((a,), (), parts[0])
    expr = field(0, 1)
    for _ in range(31):
        expr = ("*", expr, field(0, 1))
    tiny((a,), (), expr)


def shared_factors():
    # Two child keys feed a longer parent. One weighted pair cancels in
    # each bucket, another survives. The repeated square has two users.
    parent = tuple((k, 2 * k - 1, k + 2, 3 - k) for k in range(-2, 7))
    child = ((0, 1, 2, 1), (0, 3, 4, -2), (1, 2, 3, 5))
    leaf = ((0, 1, 2, 1), (1, 3, -1, -2), (1, 4, 3, 1))
    for a, b in ((0, 1), (1, 0)):
        tables = (parent, child) if a == 0 else (child, parent)
        u, v, w = (field(b, j) for j in range(1, 4))
        x, y, z = (field(a, j) for j in range(1, 4))
        zero = ("-", ("*", 3, u), ("*", 2, v))
        other = ("+", 4, ("*", -7, w))
        blend = ("+", ("*", x, zero), ("*", y, other))
        shared = ("*", ("+", x, z), ("*", u, u))
        expr = ("-", blend, shared)
        for op in TEST:
            edges = ((0, 0, op, 0),)
            tiny(tables, edges, ("*", x, zero), 0)
            tiny(tables, edges, expr)
            # The nested case must preserve all factors from the leaf.
            for extra in ("==", ">", "!="):
                tree = edges + ((b, 1, extra, 0),)
                nested = ("+", ("*", expr, field(2, 2)), ("*", field(2, 3), x))
                tiny(tables + (leaf,), tree, nested)


def uniform_cuts():
    # Every parent takes the same cut. It can admit zero, some or all keys.
    expr = ("+", ("*", field(0, 3), field(1, 2)), ("-", 1, field(1, 3)))
    for keys in ((1, 1, 1), (3, 1, 1), (3, 2, 1)):
        child = tuple((k, 0, 2 - j, j - 5) for j, k in enumerate(keys))
        for cut in range(5):
            parent = tuple((cut, j, 0, -j) for j in range(4))
            for op in TEST:
                tiny((parent, child), ((0, 0, op, 0),), expr)


def mixed_products():
    # Products of sums make the same child projection serve multiple terms.
    rng = Random(821)
    for _ in range(96):
        tables = tuple(tuple(tuple(rng.randint(-2, 2) for _ in range(4))
                             for _ in range(n)) for n in (3, 2, 5, 2, 2))
        edges = tuple((rng.randrange(i), rng.randrange(2), rng.choice(tuple(TEST)),
                       rng.randrange(2)) for i in range(1, 5))
        expr = 1
        for i in range(5):
            term = (rng.choice(("+", "-")), field(i, 2), rng.choice((field(i, 3), 1)))
            expr = ("*", expr, term)
        tiny(tables, edges, expr)


def large():
    # Each weakly ordered four-bit chain has five possible bit patterns.
    # There is one ascending pattern starting with 1 and one descending
    # pattern ending with 1. Four ascending patterns end with 1.
    m = 256
    binary = ((0, 3, -1, 0), (1, 5, 2, 0)) * m
    edges = ((0, 0, "<=", 0), (1, 0, "<=", 0), (2, 0, "<=", 0), (0, 0, "*", 0),
             (4, 0, ">=", 0), (5, 0, ">=", 0), (6, 0, ">=", 0))
    expr = ("-", ("+", ("*", field(0, 0), field(7, 0)), ("*", 7, field(3, 0))), 5)
    verify((binary,) * 8, edges, expr, (1 + 7 * 4 * 5 - 5 * 25) * m**8)
    verify((binary,) * 8, edges, -1, -25 * m**8)
    assert 25 * m**8 > 2**64

    # All rows match. The 64 distinct terms cross the working block limit.
    n = 1025
    tables = tuple(((i + 1, 0, 0, 0),) * n for i in range(8))
    edges = tuple((i, 0, "<", 0) for i in range(7))
    expr = ("+", field(0, 0), 1)
    for i in range(1, 6):
        expr = ("*", expr, ("+", field(i, 0), 1))
    verify(tables, edges, expr, prod(range(2, 8)) * n**8)

    # The two equality chains of choices cross the same block boundary.
    m = 513
    tables = tuple(((0, i + 1, 0, 0), (1, -i - 2, 0, 0)) * m for i in range(8))
    edges = tuple((i, 0, "==", 0) for i in range(7))
    expr = ("+", field(0, 1), 1)
    for i in range(1, 6):
        expr = ("*", expr, ("+", field(i, 1), 1))
    verify(tables, edges, expr, (prod(range(2, 8)) + prod(range(1, 7))) * m**8)

    # Maximum-sized independent tables. The product of field sums inside
    # a row would be wrong, even though every table is independent.
    m = 8192
    pair = ((-1_000_000, 9, 0, 0), (1_000_000, 7, 0, 0)) * m
    edges = tuple((0, 0, "*", 0) for _ in range(7))
    expr = ("-", ("*", field(5, 0), field(5, 1)), field(0, 0))
    verify((pair,) * 8, edges, expr, -1_000_000 * (2 * m)**8)


def main():
    orientations()
    identities()
    shared_factors()
    uniform_cuts()
    mixed_products()
    for seed in range(768):
        query = seeded(seed)
        try:
            tiny(*query)
        except Exception as exc:
            raise AssertionError((seed, query)) from exc
    large()
    print("Passed 768 seeded cases, 96 products of sums, both orientations and large checks.")


if __name__ == "__main__":
    main()
