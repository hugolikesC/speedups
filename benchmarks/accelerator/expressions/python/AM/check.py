"""Independent exhaustive checks of the row selection and expression semantics."""

from itertools import product
from math import prod
from operator import eq, ge, gt, le, lt, ne
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


TEST = {"==": eq, ">=": ge, "<": lt, "!=": ne, ">": gt, "<=": le, "*": lambda x, y: True}


def value(expr, selected):
    if type(expr) is int:
        return expr
    op, x, y = expr
    if op == "col":
        return selected[x][y]
    a, b = value(x, selected), value(y, selected)
    if op == "*":
        return a * b
    if op == "+":
        return a + b
    assert op == "-"
    return a - b


def shape(expr):
    if type(expr) is int or expr[0] == "col":
        return 1, 1, 1
    op, x, y = expr
    n, h, terms = shape(x)
    m, d, others = shape(y)
    return n + m + 1, max(h, d) + 1, terms * others if op == "*" else terms + others


def oracle(tables, edges, group, expr):
    assert prod(max(1, len(table)) for table in tables) <= 4096
    totals = {}
    for rows in product(*tables):
        for child, (p, a, op, b) in enumerate(edges, 1):
            if not TEST[op](rows[p][a], rows[child][b]):
                break
        else:
            k = rows[0][group]
            count, total = totals.get(k, (0, 0))
            totals[k] = count + 1, total + value(expr, rows)
    return tuple((label, *totals[label]) for label in sorted(totals))


def verify(tables, edges, group, expr, expected=None, large=False):
    nodes, depth, terms = shape(expr)
    assert nodes <= 95 and depth <= 32 and terms <= 64
    if not large:
        result = oracle(tables, edges, group, expr)
        if expected is not None:
            assert result == expected, (edges, result, expected)
        expected = result
    got = solve(tables, edges, group, expr)
    assert type(got) is tuple
    assert all(type(t) is tuple and len(t) == 3 for t in got)
    assert all(type(v) is int for t in got for v in t)
    assert all(t[1] > 0 for t in got)
    assert got == expected, (edges, group, expr, got, expected)


def orientation():
    root = ((-4, 2, 0, 0),)
    child = ((0, 9, 3, 40), (0, 9, 2, 20), (0, 9, 1, 10), (0, 9, 2, 30))
    expected = {
        "==": (2, 50), "!=": (2, 50), "*": (4, 100), ">=": (3, 60),
        ">": (1, 10), "<": (1, 40), "<=": (3, 90),
    }
    for op, answer in expected.items():
        verify((root, child), ((0, 1, op, 2),), 0, ("col", 1, 3), ((-4, *answer),))

    # The first 64 thresholds coincide. Later ones include both outside regions.
    roots = tuple((i % 5, 2 if i < 64 else i - 72, i, -i) for i in range(100))
    grand = ((9, 2, 0, 1), (9, 7, 0, 1), (9, 1, 0, 1))
    expr = ("+", ("*", ("col", 0, 2), ("col", 1, 3)), ("col", 2, 1))
    for op in TEST:
        edges = ((0, 1, op, 2), (1, 1, "==", 0))
        verify((roots, child, grand), edges, 0, expr)
        verify((roots[::-1], child[::-1], grand), edges, 0, expr)
        # Compare filtering a single threshold with later tests on its children.
        verify((roots[:4], child, grand), edges, 0, expr)
        # The incoming key is all that a count-only leaf needs.
        verify((roots, child), edges[:1], 0, -3)
        verify((roots[::-1], child), edges[:1], 0, ("col", 0, 2))


def examples():
    x, y = ("col", 0, 0), ("col", 0, 1)
    rows = ((1, 10, 3, 0), (2, -3, 5, 0), (1, 10, 3, 0))
    verify((rows,), (), 3, ("*", x, y), ((0, 3, 14),))
    verify((rows,), (), 3, ("-", ("*", x, y), ("*", y, x)), ((0, 3, 0),))
    verify((rows,), (), 0, -7, ((1, 2, -14), (2, 1, -7)))
    verify(((),), (), 0, 0, ())
    verify((rows, ()), ((0, 0, "*", 0),), 1, x, ())
    verify((rows, rows), ((0, 0, ">", 2),), 1, x, ())

    # A shared equality key can be read through any ancestor. Expressions that
    # cancel on that key must still count every duplicate match.
    chain = ((0, 0, "==", 0), (1, 0, "==", 0))
    z = ("col", 2, 0)
    verify((rows,) * 3, chain, 0, ("-", z, x), ((1, 8, 0), (2, 1, 0)))
    verify((rows,) * 3, chain, 0, ("*", z, x), ((1, 8, 8), (2, 1, 4)))

    # A scalar from a cross product may be used alone or alongside a varying
    # root term. The constant offset scales with the number of selections.
    cross = ((0, 2, "*", 0), (0, 3, "*", 1))
    two = ("+", ("*", ("col", 1, 1), z), ("-", ("col", 2, 1), 9))
    verify((rows,) * 3, cross, 0, two)
    verify((rows,) * 3, cross, 0, ("-", two, ("*", x, y)))

    # Maximum degree and maximum depth, including an exponent in field three.
    high = ((0, 0, 0, -1_000_000), (0, 0, 0, 1_000_000))
    p = ("col", 0, 3)
    for _ in range(4):
        p = ("*", p, p)
    verify((high,), (), 0, ("*", p, ("*", p, p)), ((0, 2, 2 * 10**288),))
    deep = x
    for _ in range(31):
        deep = ("*", x, deep)
    verify((rows,), (), 3, deep, ((0, 3, 2 + 2**32),))

    # Six independent binomial choices yield 64 distinct products.
    tables = tuple(((i + 1, 1, -1, 1), (-i, 3, 1, 0)) for i in range(8))
    tree = 1
    for i in range(6):
        tree = ("*", tree, ("+", ("col", i, 0), ("col", i + 1, 1)))
    edges = ((0, 3, ">=", 3), (0, 3, "==", 3), (1, 3, "!=", 3),
             (1, 3, "*", 3), (2, 3, "<=", 3), (4, 3, "<", 3), (6, 3, ">", 3))
    verify(tables, edges, 3, tree)


def random_case(seed):
    rng = Random(seed)
    count = rng.randint(1, 6)
    tables, edges = [], []
    values = (-1_000_000, -3, -2, -1, 0, 0, 1, 2, 3, 1_000_000)
    anchored = seed % 3 != 0
    for i in range(count):
        rows = []
        for j in range(rng.randint(1, 3)):
            if j and rng.randrange(4) == 0:
                rows.append(rng.choice(rows))
            elif anchored and not j:
                rows.append(tuple(rng.randint(-3, 3) for _ in range(4)))
            else:
                rows.append(tuple(rng.choice(values) for _ in range(4)))
        if i:
            p = rng.randrange(i)
            a, b = rng.randrange(4), rng.randrange(4)
            op = rng.choice(tuple(TEST))
            edges.append((p, a, op, b))
            if anchored and op != "*":
                delta = {"<": 1, ">": -1, "!=": 1}.get(op, 0)
                key = tables[p][0][a] + delta
                rows[0] = rows[0][:b] + (key,) + rows[0][b + 1:]
        tables.append(tuple(rows))
    if seed % 29 == 0:
        tables[rng.randrange(count)] = ()

    def leaf():
        return ("col", rng.randrange(count), rng.randrange(4))

    def expression(leaves):
        if leaves == 1:
            return rng.choice(values) if rng.randrange(4) == 0 else leaf()
        split = rng.randrange(1, leaves)
        return (rng.choice(("+", "-", "*", "*")), expression(split), expression(leaves - split))

    x = leaf()
    if seed % 8 == 0:
        expr = rng.choice(values)
    elif seed % 8 == 1:
        expr = x
    elif seed % 8 == 2:
        expr = ("*", ("*", x, x), leaf())
    elif seed % 8 == 3:
        t = expression(5)
        expr = ("-", t, t)
    else:
        expr = expression(rng.randint(2, 11))
    return tuple(tables), tuple(edges), rng.randrange(4), expr


def huge_counts():
    # Every operator accepts all 512**8 choices. Do not enumerate them.
    keys = (2, 2, 1, 2, 3, 2, 4, -1)
    ops = ("==", ">", ">=", "<", "<=", "!=", "*")
    edges = tuple((0, 3, op, 3) for op in ops)
    m = 1_000_000
    tables = tuple(((m, -m, 1, k), (-m, m, 0, k)) * 256 for k in keys)
    count = 512**8
    local = ("*", ("col", 0, 0), ("col", 0, 1))
    mixed = ("*", ("col", 1, 0), ("col", 2, 0))
    tree = ("+", 11, ("+", local, mixed))
    verify(tables, edges, 3, tree, ((2, count, (11 - m * m) * count),), large=True)
    verify(tables, edges, 3, mixed, ((2, count, 0),), large=True)

    # Prefix sizes run from 1 to n. Six unreferenced tables multiply every term.
    n = 64
    line = tuple((i, -5, 1, 3) for i in range(n))
    tables = (line, line[::-1]) + tables[2:]
    edges = ((0, 0, ">=", 0),) + ((0, 0, "*", 0),) * 6
    count = n * (n + 1) // 2 * 512**6
    total = n * (n - 1) * (n + 1) // 6 * 512**6
    verify(tables, edges, 1, ("-", ("col", 0, 0), ("col", 1, 0)),
           ((-5, count, total),), large=True)


if __name__ == "__main__":
    orientation()
    examples()
    for seed in range(840):
        verify(*random_case(seed))
    huge_counts()
    print("Orientation, 840 seeded cases and closed-form checks passed.")
