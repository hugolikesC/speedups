"""Exhaustive tiny comparisons and closed forms for very large joins."""

import operator
import sys
from itertools import product
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


COMPARE = {
    "==": operator.eq, "<": operator.lt, "<=": operator.le,
    ">": operator.gt, ">=": operator.ge, "!=": operator.ne,
    "*": lambda x, y: True,
}
ARITHMETIC = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def value(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    return ARITHMETIC[op](value(a, rows), value(b, rows))


def oracle(tables, edges, group, expr):
    assert prod(max(1, len(table)) for table in tables) <= 4096
    entries = {}
    for rows in product(*tables):
        if all(COMPARE[op](rows[p][a], rows[i][b])
               for i, (p, a, op, b) in enumerate(edges, 1)):
            entries.setdefault(rows[0][group], []).append(value(expr, rows))
    return tuple((k, len(items), sum(items)) for k, items in sorted(entries.items()))


def check(tables, edges, group, expr, expected=None):
    if expected is None:
        expected = oracle(tables, edges, group, expr)
    result = solve(tables, edges, group, expr)
    assert type(result) is tuple
    for triple in result:
        assert type(triple) is tuple and len(triple) == 3
        assert all(type(x) is int for x in triple) and triple[1] > 0
    assert result == expected, (edges, group, expr, result, expected)


def hand_checks():
    parent = ((-3, 8, 0, 7),)
    child = ((5, -1, 0, 3), (11, 0, 0, 1), (-4, 0, 0, 1), (13, 1, 0, 0))
    # Compare a parent zero with child keys -1, 0, 0, 1 in this orientation.
    results = {
        "==": (2, 7), "!=": (2, 18), "<": (1, 13), "<=": (3, 20),
        ">": (1, 5), ">=": (3, 12), "*": (4, 25),
    }
    for op, pair in results.items():
        edge = ((0, 2, op, 1),)
        check((parent, child), edge, 3, ("col", 1, 0), ((7, *pair),))
        wider = parent + ((5, 7, -2, 1), (3, 0, 2, -5))
        check((wider, child), edge, 3, ("*", ("col", 0, 0), ("col", 1, 0)))
        check((parent, ()), edge, 0, 3, ())
        check(((), child), edge, 3, 0, ())
    check((parent, parent), ((0, 1, "!=", 1),), 1, 7, ())
    check((parent, child), ((0, 0, "==", 0),), 1, -8, ())
    check((child,), (), 1, 0)
    check((child,), (), 1, ("*", ("col", 0, 0), ("col", 0, 0)))

    # The child could send A+B, A and B, or just the two independent columns.
    a, b = ("col", 1, 0), ("col", 1, 3)
    x, y, z = ("col", 0, 0), ("col", 0, 1), ("col", 0, 3)
    expr = ("+", ("*", x, ("+", a, b)), ("+", ("*", y, a), ("*", z, b)))
    check((child, child), ((0, 1, "<=", 1),), 2, expr)
    check((child, child), ((0, 1, "*", 1),), 2, ("-", expr, expr))

    # Two different child keys have identical vectors. An absent key still
    # filters its parent. Changing just one credit invalidates uniformity.
    roots = ((0, 3, 1, -3), (1, 2, 8, 6), (2, 4, 9, 9))
    equal = ((0, 4, 0, 0), (1, 4, 0, 0))
    edge = ((0, 0, "==", 0),)
    term = ("*", ("col", 0, 1), ("col", 1, 1))
    check((roots, equal), edge, 3, term, ((-3, 1, 12), (6, 1, 8)))
    check((roots, (equal[0], (1, -4, 0, 0))), edge, 3, term,
          ((-3, 1, 12), (6, 1, -8)))
    check((roots, equal), edge, 3, ("-", ("col", 0, 0), ("col", 1, 0)),
          ((-3, 1, 0), (6, 1, 0)))

    # Exercise all 95 nodes and exponent 48 in the last field block.
    v = ("col", 7, 3)
    power = ("*", ("*", v, v), v)
    for _ in range(4):
        power = ("*", power, power)
    last = ((1, 0, 0, 1000000), (1, 0, 0, -1000000))
    check((parent,) * 7 + (last,), ((0, 0, "*", 0),) * 7, 3, power,
          ((7, 2, 2 * 10**288),))


def random_expr(rng, sources, depth):
    if not depth or rng.randrange(8) == 0:
        if rng.randrange(5) == 0:
            return rng.choice((-1000000, -2, 0, 1, 1000000))
        return "col", rng.randrange(sources), rng.randrange(4)
    op = rng.choice(("+", "-", "*", "*"))
    x = random_expr(rng, sources, depth - 1)
    y = x if rng.randrange(6) == 0 else random_expr(rng, sources, depth - 1)
    return op, x, y


def tiny(seed):
    rng = Random(seed)
    n = 1 + seed % 8
    edges = []
    tables = []
    plant = seed % 3 != 0
    for i in range(n):
        if i:
            p = rng.choice((0, i - 1, rng.randrange(i)))
            a, b = rng.randrange(4), rng.randrange(4)
            op = rng.choice(tuple(COMPARE))
            edges.append((p, a, op, b))
        rows = []
        for j in range(rng.randint(1, 2 if n > 6 else 3)):
            if j and rng.randrange(5) == 0:
                rows.append(rng.choice(rows))
                continue
            pool = (-4, -1, 0, 1, 3) if plant else (-1000000, -1, 0, 1000000)
            row = [rng.choice(pool) for _ in range(4)]
            if plant and i and j == 0 and op != "*":
                step = {"==": 0, "<=": 0, ">=": 0, "<": 1, ">": -1, "!=": 1}[op]
                row[b] = tables[p][0][a] + step
            rows.append(tuple(row))
        tables.append(rows)
    if seed % 19 == 0:
        tables[rng.randrange(n)] = []
    for table in tables:
        rng.shuffle(table)
    expr = random_expr(rng, n, 3)
    return tuple(map(tuple, tables)), tuple(edges), rng.randrange(4), expr


def dense_mixed(seed):
    """Keep a matching path while forcing many different projections."""
    rng = Random(seed)
    tables = []
    edges = []
    for i in range(8):
        key = 0
        if i:
            p = rng.randrange(i)
            op = tuple(COMPARE)[(i + seed) % 7]
            edges.append((p, 0, op, 0))
            key = tables[p][0][0] + {"<": 1, ">": -1, "!=": 1}.get(op, 0)
        tables.append(((key, i + 1, -2, 5), (key + 1, -i, 4, -3)))
    expr = 1
    for _ in range(6):
        a = ("col", rng.randrange(8), rng.randrange(4))
        b = ("col", rng.randrange(8), rng.randrange(4))
        expr = ("*", expr, (rng.choice(("+", "-")), a, b))
    return tuple(tables), tuple(edges), rng.randrange(4), expr


def large_checks():
    tables = tuple(((i, 7, (-1)**i * 1000000, 7 - i),) * 512 for i in range(8))
    edges = ((0, 1, "==", 1), (0, 0, "<", 0), (1, 0, "<=", 0),
             (1, 3, ">", 3), (2, 3, ">=", 3), (2, 0, "!=", 0), (3, 2, "*", 2))
    count = 1 << 72
    expr = ("-", ("*", ("col", 0, 2), ("col", 7, 2)), ("col", 4, 2))
    check(tables, edges, 1, expr, ((7, count, -(10**12 + 10**6) * count),))

    # Every row matches. Each of the six paired terms has mean 3.
    rows = ((-1, 1, 2, 3), (1, 1, 4, 5)) * 256
    tables = (rows,) * 8
    edges = ((0, 1, "==", 1),) * 7
    expr = 1
    for i in range(6):
        expr = ("*", expr, ("+", ("col", i, 0), ("col", i, 2)))
    check(tables, edges, 1, expr, ((1, count, count * 3**6),))
    check(tables, edges, 1, ("col", 3, 0), ((1, count, 0),))


if __name__ == "__main__":
    hand_checks()
    for seed in range(560):
        check(*tiny(seed))
    for seed in range(560, 624):
        check(*dense_mixed(seed))
    large_checks()
    print("All hand checks, 624 seeded comparisons and large identities passed")
