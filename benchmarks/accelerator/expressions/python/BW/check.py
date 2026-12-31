"""Check tree queries against a direct interpreter on bounded products."""

import sys
from itertools import product
from math import prod
from operator import eq, ge, gt, le, lt, ne
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


OPS = {"<": lt, "<=": le, "==": eq, "!=": ne, ">=": ge, ">": gt, "*": lambda a, b: True}


def col(i, field):
    return ("col", i, field)


def interpret(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    x = interpret(a, rows)
    y = interpret(b, rows)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def shape(node, width):
    if type(node) is int:
        assert abs(node) <= 1000000
        return 1, 1, 1
    assert type(node) is tuple and len(node) == 3
    op, a, b = node
    if op == "col":
        assert type(a) is int and type(b) is int and 0 <= a < width and 0 <= b < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    x, dx, tx = shape(a, width)
    y, dy, ty = shape(b, width)
    return x + y + 1, max(dx, dy) + 1, tx * ty if op == "*" else tx + ty


def brute(tables, edges, group, expr):
    assert prod(max(1, len(t)) for t in tables) <= 1024
    counts = {}
    sums = {}
    for rows in product(*tables):
        for i, (parent, a, op, b) in enumerate(edges, 1):
            if not OPS[op](rows[parent][a], rows[i][b]):
                break
        else:
            label = rows[0][group]
            counts[label] = counts.get(label, 0) + 1
            sums[label] = sums.get(label, 0) + interpret(expr, rows)
    return tuple((k, counts[k], sums[k]) for k in sorted(counts))


def exact(tables, edges, group, expr, expected=None):
    assert type(tables) is tuple and 1 <= len(tables) <= 8
    assert type(group) is int and 0 <= group < 4
    assert type(edges) is tuple and len(edges) + 1 == len(tables)
    for i, (p, a, op, b) in enumerate(edges, 1):
        assert type(p) is int and 0 <= p < i and op in OPS
        assert type(a) is int and type(b) is int and 0 <= a < 4 and 0 <= b < 4
    nodes, depth, terms = shape(expr, len(tables))
    assert nodes <= 95 and depth <= 32 and terms <= 64
    if expected is None:
        expected = brute(tables, edges, group, expr)
    result = solve(tables, edges, group, expr)
    assert type(result) is tuple
    for row in result:
        assert type(row) is tuple and len(row) == 3
        assert all(type(x) is int for x in row) and row[1] > 0
    assert result == expected, (tables, edges, group, expr, expected, result)
    return result


def orientation():
    parent = ((11, 30, 0, -9),)
    child = ((4, 1, 0, 0), (7, 0, 0, 0), (-3, -1, 0, 0), (-1, 0, 0, 0))
    expected = {"<": (1, 4), "<=": (3, 10), ">": (1, -3), ">=": (3, 3),
                "==": (2, 6), "!=": (2, 1), "*": (4, 7)}
    for op, (count, total) in expected.items():
        edges = ((0, 2, op, 1),)
        assert exact((parent, child), edges, 3, col(1, 0)) == ((-9, count, total),)
        boundaries = tuple((0, k, k, k) for k in (1000000, 0, -2, -1000000, 1, -1, 2))
        exact((boundaries, child), edges, 1, ("-", col(0, 2), col(1, 0)))
        exact((child, boundaries), ((0, 1, op, 2),), 1, ("*", col(0, 0), col(1, 1)))


def random_expr(rng, width, leaves):
    if leaves == 1:
        if rng.randrange(5) == 0:
            return rng.choice((-1000000, -2, 0, 1, 3, 1000000))
        return col(rng.randrange(width), rng.randrange(4))
    a = rng.randint(1, leaves - 1)
    op = rng.choice(("+", "-", "*", "*"))
    return op, random_expr(rng, width, a), random_expr(rng, width, leaves - a)


def random_case(seed):
    rng = Random(seed)
    width = rng.randint(1, 8)
    rows = []
    edges = []
    for child in range(width):
        count = rng.randint(1, 3 if width <= 5 else 2)
        table = [[rng.randint(-3, 3) for _ in range(4)] for _ in range(count)]
        if child:
            parent = (0, child - 1, rng.randrange(child))[seed % 3]
            a, b, op = rng.randrange(4), rng.randrange(4), rng.choice(tuple(OPS))
            edges.append((parent, a, op, b))
            if seed % 4:
                # Many trials have at least one witness, including strict joins.
                key = rows[parent][0][a]
                table[0][b] = key + {"<": 1, "!=": 1, ">": -1}.get(op, 0)
        if count > 1 and rng.randrange(4) == 0:
            table[-1] = table[0].copy()
        rows.append(table)
    if seed % 17 == 0:
        rows[rng.randrange(width)] = []
    for table in rows:
        rng.shuffle(table)
    tables = tuple(tuple(map(tuple, table)) for table in rows)
    expr = random_expr(rng, width, rng.randint(1, 9 if seed % 23 == 0 else 10))
    if seed % 23 == 0:
        expr = ("-", expr, expr) if seed % 2 else ("-", col(0, 1), col(0, 1))
    return tables, tuple(edges), rng.randrange(4), expr


def multiply(terms):
    if len(terms) == 1:
        return terms[0]
    half = len(terms) // 2
    return ("*", multiply(terms[:half]), multiply(terms[half:]))


def aligned_paths():
    # Coincident edge keys allow contraction by key, but arithmetic still
    # depends on fields that differ within each bucket of physical rows.
    a = ((-2, 5, 4, -3), (3, -2, 2, 9), (-2, -1, 2, -8), (3, 2, 7, -3))
    b = ((-2, -5, 7, 8), (-2, 0, -3, 5), (3, 4, 1, 2), (3, -7, 0, 3))
    c = ((-2, 3, 1, 5), (3, 2, 0, 1))
    expr = ("-", ("*", col(0, 1), ("*", col(1, 1), col(1, 2))),
            ("*", col(1, 3), ("+", col(2, 3), col(3, 0))))
    for first in OPS:
        for second in OPS:
            chain = ((0, 0, first, 0), (1, 0, second, 0), (2, 0, "<=", 0))
            star = ((0, 0, first, 0), (0, 0, second, 0), (0, 0, "!=", 0))
            exact((a, b, c, c), chain, 0, expr)
            exact((a, b, c, c), star, 0, expr)

    # Two unequal parent keys with one shared cut. Equal match counts on
    # other edges must not be mistaken for equal matching sets.
    other = ((-3, 1, 1, 1), (4, 3, 3, -1))
    edges = ((0, 0, "<", 0), (0, 0, "==", 0), (1, 1, "*", 3))
    exact((a, other, c, b), edges, 0, expr)


def wide_message():
    # All 64 monomials have different projections on both tables. The
    # first child is processed last and occupies the highest selector byte.
    data = ((-1, 2, 3, 4), (3, 5, -2, 1))
    edges = ((0, 0, "==", 0),) * 7
    factors = [("*", col(0, 2), col(1, 2))]
    for i in range(6):
        term = ("*", col(0, i % 4), col(1, i % 4))
        factors.append(("+", 1, term if i < 4 else ("*", term, term)))
    exact((data,) * 8, edges, 0, multiply(factors))


def identities():
    a = ((9, 2, -3, 4), (9, -2, 3, -4))
    b = ((2, 1, 0, 7), (2, 1, 0, 7), (-3, -1, 0, 7))
    x, y = col(0, 1), col(0, 2)
    assert exact((a,), (), 0, ("*", x, y)) == ((9, 2, -12),)
    assert exact((a,), (), 0, ("*", x, x)) == ((9, 2, 8),)
    assert exact((a,), (), 0, x) == ((9, 2, 0),)
    assert exact((a, b), ((0, 2, "*", 0),), 0, 5) == ((9, 6, 30),)
    assert exact((a, b), ((0, 0, "==", 3),), 0, 0) == ()
    assert exact((a, ()), ((0, 1, "*", 2),), 3, x) == ()
    assert exact(((),), (), 0, 6) == ()
    cancel = ("-", ("*", x, col(1, 0)), ("*", col(1, 0), x))
    assert exact((a, b), ((0, 1, ">=", 0),), 0, cancel) == ((9, 4, 0),)

    # Mixed branches including a detached subtree below a constrained node.
    tables = (a, b, a, a, b, a, b)
    edges = ((0, 1, ">=", 0), (1, 0, "*", 3), (0, 0, "==", 0),
             (2, 2, "<", 0), (3, 1, "!=", 2), (0, 1, "<=", 0))
    factors = tuple(("+", col(i, 1), col(0, 3)) for i in range(1, 7))
    exact(tables, edges, 1, multiply(factors))
    exact(tables, edges, 0, ("+", ("*", col(4, 0), col(1, 0)), 7))

    maximum = ((1000000, 1000000, 1000000, 1000000), (-1, 2, -3, 4))
    exact((maximum,), (), 0, multiply(tuple(col(0, i % 4) for i in range(48))))


def large():
    # Each block of identical rows is a set of distinct physical choices.
    size = 1024
    tables = tuple(((7, i, -3, 2),) * size for i in range(8))
    count = size**8
    assert count > 2**64
    score = ("+", ("*", ("+", col(0, 0), col(2, 2)), ("-", col(1, 1), col(5, 3))),
             ("*", col(3, 1), col(7, 3)))
    star = tuple((0, 0, "==", 0) for _ in range(7))
    chain = ((0, 1, "<", 1), (1, 1, "!=", 1), (2, 0, "<=", 0), (3, 0, ">=", 0),
             (4, 0, ">", 2), (5, 0, "==", 0), (6, 3, "*", 1))
    cross = tuple((0, 1, "*", 2) for _ in range(7))
    for edges in (star, chain, cross):
        exact(tables, edges, 0, score, ((7, count, 2 * count),))
        exact(tables, edges, 0, 0, ((7, count, 0),))

    # Two different matching sets per edge prevent scalar elimination.
    halves = tuple(((0, i, 2, 3),) * 512 + ((1, i, -1, 4),) * 512 for i in range(8))
    score = ("*", ("+", col(0, 2), col(1, 2)), ("-", col(6, 1), col(7, 3)))
    k = 512**8
    exact(halves, star, 0, score, ((0, k, 12 * k), (1, k, -4 * k)))


def main():
    orientation()
    identities()
    aligned_paths()
    wide_message()
    seen = set()
    nonempty = 0
    for seed in range(720):
        args = random_case(seed)
        seen.update(edge[2] for edge in args[1])
        if exact(*args):
            nonempty += 1
    assert seen == set(OPS) and nonempty > 400
    large()
    print("Passed orientation, identity, 720 seeded and large-count checks.")


if __name__ == "__main__":
    main()
