"""Independent direct checks for the arithmetic tree solver."""

from itertools import product
from math import prod
from operator import eq, ge, gt, le, lt, ne
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


OPS = {"==": eq, "!=": ne, "<": lt, "<=": le, ">": gt, ">=": ge, "*": None}


def evaluate(node, rows):
    if type(node) is int:
        return node
    op, left, right = node
    if op == "col":
        return rows[left][right]
    a = evaluate(left, rows)
    b = evaluate(right, rows)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    assert op == "*"
    return a * b


def exhaustive(tables, edges, group, expr):
    assert prod(map(len, tables)) <= 4096
    counts, totals = {}, {}
    for rows in product(*tables):
        for i, (parent, a, op, b) in enumerate(edges, 1):
            if op != "*" and not OPS[op](rows[parent][a], rows[i][b]):
                break
        else:
            key = rows[0][group]
            counts[key] = counts.get(key, 0) + 1
            totals[key] = totals.get(key, 0) + evaluate(expr, rows)
    return tuple((key, counts[key], totals[key]) for key in sorted(counts))


def shape(expr, n):
    if type(expr) is int:
        assert -1000000 <= expr <= 1000000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    if op == "col":
        assert type(a) is int and 0 <= a < n
        assert type(b) is int and 0 <= b < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    ln, ld, lt_count = shape(a, n)
    rn, rd, rt_count = shape(b, n)
    terms = lt_count * rt_count if op == "*" else lt_count + rt_count
    return ln + rn + 1, 1 + max(ld, rd), terms


def check(tables, edges, group, expr, label):
    assert type(tables) is tuple and 1 <= len(tables) <= 8
    for table in tables:
        assert type(table) is tuple and len(table) <= 16384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -1000000 <= x <= 1000000 for x in row)
    assert type(group) is int and 0 <= group < 4
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for i, (p, a, op, b) in enumerate(edges, 1):
        assert all(type(x) is int for x in (p, a, b))
        assert 0 <= p < i and 0 <= a < 4 and 0 <= b < 4 and op in OPS
    nodes, depth, terms = shape(expr, len(tables))
    assert nodes <= 95 and depth <= 32 and terms <= 64
    reference = exhaustive(tables, edges, group, expr)
    actual = solve(tables, edges, group, expr)
    assert type(actual) is tuple
    for triple in actual:
        assert type(triple) is tuple and len(triple) == 3
        assert all(type(x) is int for x in triple) and triple[1] > 0
    assert reference == actual, (label, reference, actual, tables, edges, group, expr)
    return actual


def orientation():
    parent = ((4, 1, -4, 3), (-6, 0, 11, 3), (-6, 0, 11, 3))
    child = ((7, 0, 3, -2), (7, 0, 0, -1), (9, 1, -2, 7),
             (8, 9, 0, 3), (-4, 2, 1, 6))
    answers = {
        "==": ((-6, 4, 4), (4, 1, 6)),
        "!=": ((-6, 6, 22), (4, 4, 7)),
        "<": ((-6, 4, 8), (4, 1, -2)),
        "<=": ((-6, 8, 12), (4, 2, 4)),
        ">": ((-6, 2, 14), (4, 3, 9)),
        ">=": ((-6, 6, 18), (4, 4, 15)),
        "*": ((-6, 10, 26), (4, 5, 13)),
    }
    for op, answer in answers.items():
        edges = ((0, 1, op, 2),)
        assert check((parent, child), edges, 0, ("col", 1, 3), op) == answer
    # Opposite inclusive comparisons and inequality consult the same ranks.
    edges = ((0, 1, ">=", 2), (0, 1, "<=", 2), (0, 1, "!=", 2))
    expr = ("*", ("+", ("col", 1, 0), ("col", 3, 3)), ("col", 2, 3))
    check((parent, child, child, child), edges, 1, expr, "shared order")


def small_domains():
    # Exercise every single-bin shortcut and the gaps between distinct cuts.
    domains = ((-2,), (0,), (2,), (-2, 2), (-2, 0, 2), (0, 2, 0), (-1, 1))
    x, y = ("col", 0, 1), ("col", 1, 2)
    expr = ("+", ("*", x, y), ("-", ("col", 1, 3), ("col", 0, 0)))
    for op in OPS:
        for left, right in product(domains, repeat=2):
            parents = tuple((key, i - 1, 7, 3) for i, key in enumerate(left))
            children = tuple((1, 2, i - 1, key) for i, key in enumerate(right))
            check((parents, children), ((0, 0, op, 3),), 0, expr, "tiny ranks")


def expression(rng, n, leaves, budget):
    if leaves == 1:
        if rng.randrange(5) == 0:
            return rng.randint(-5, 5)
        return "col", rng.randrange(n), rng.randrange(4)
    left = rng.randrange(1, leaves)
    op = "*" if budget == 1 else rng.choice(("+", "-", "*", "*"))
    if op == "*":
        a = rng.randint(1, min(8, budget))
        b = budget // a
    else:
        a = rng.randrange(1, budget)
        b = budget - a
    return (op, expression(rng, n, left, a), expression(rng, n, leaves - left, b))


def seeded():
    operators = tuple(OPS)
    exercised = set()
    for seed in range(768):
        rng = Random(seed)
        n = 1 + seed % 6
        tables, edges = [], []
        for i in range(n):
            domain = (-999990, -2, 0, 1, 999990) if seed % 7 == 0 else (-3, -1, 0, 1, 3)
            rows = [[rng.choice(domain) for _ in range(4)] for _ in range(rng.randint(1, 3))]
            if i:
                p, a, b = rng.randrange(i), rng.randrange(4), rng.randrange(4)
                op = operators[(seed + i) % len(operators)]
                exercised.add(op)
                edges.append((p, a, op, b))
                if seed % 4 and op != "*":
                    key = tables[p][0][a]
                    delta = {"<": 1, "<=": 0, ">": -1, ">=": 0, "==": 0, "!=": 1}[op]
                    rows[0][b] = key + delta
            if seed % 5 == 0:
                rows.append(rows[0])
            tables.append(tuple(map(tuple, rows)))
        if seed % 31 == 0:
            tables[rng.randrange(n)] = ()
        expr = expression(rng, n, rng.randint(1, 24), 64)
        check(tuple(tables), tuple(edges), rng.randrange(4), expr, seed)
    assert exercised == set(OPS)


def tree(op, items):
    if len(items) == 1:
        return items[0]
    mid = len(items) // 2
    return op, tree(op, items[:mid]), tree(op, items[mid:])


def special_cases():
    a = ((-1, 2, -2, 1), (1, 2, 2, 1), (1, 2, 2, 1))
    x, y = ("col", 0, 0), ("col", 0, 2)
    zero = ("-", ("*", x, y), ("*", y, x))
    assert check((a,), (), 0, zero, "cancel") == ((-1, 1, 0), (1, 2, 0))
    assert check((a,), (), 1, ("*", y, y), "square") == ((2, 3, 12),)
    assert check((a,), (), 2, 0, "zero") == ((-2, 1, 0), (2, 2, 0))
    mostly = ((3, 1, 0, 0),) * 5 + ((3, 1, -8, 1),) + ((3, 1, 0, 0),) * 3
    assert check((mostly,), (), 0, ("col", 0, 2), "one exception") == ((3, 9, -8),)
    # A lone child key in another rank changes the filter at both tails.
    check((a, mostly), ((0, 0, "<", 2),), 0, ("col", 1, 3), "unusual cut")
    # Exact zeros have to retain groups, even after constant folding.
    check((a, a), ((0, 2, "<=", 2),), 2,
          ("*", ("-", ("col", 0, 1), 2), ("col", 1, 2)), "folded zero")
    check((a, ()), ((0, 0, "*", 1),), 0, -7, "empty")
    check((a, a), ((0, 1, "!=", 1),), 1, 1, "no matches")
    check((a, a, a), ((0, 0, "==", 0), (1, 0, "==", 0)), 0,
          ("-", x, ("col", 2, 0)), "transitive equality")
    deep = x
    for _ in range(31):
        deep = ("-", -3, deep)
    check((a,), (), 1, deep, "depth limit")

    # Repeated subtree projections along a branching tree.
    edges = ((0, 0, ">=", 0), (0, 2, "<=", 2), (1, 1, "==", 1),
             (2, 0, "*", 3), (1, 0, "!=", 0))
    terms = tuple(("+", ("col", i, 0), ("col", i, 2)) for i in range(6))
    expr = tree("*", terms)
    assert shape(expr, 6)[2] == 64
    check((a,) * 6, edges, 3, expr, "term limit")

    # Several terms use the same branches and need the other counts.
    star = ((0, 0, "<=", 0), (0, 0, ">=", 0), (0, 0, "==", 0),
            (0, 1, "!=", 0), (0, 1, "*", 1))
    terms = [("*", ("col", i, 2), ("col", j, 0))
             for i in range(4) for j in range(i, 6)]
    check((a,) * 6, star, 0, tree("+", terms), "omitted branches")

    columns = (("col", 7, 3),) * 48
    power = tree("*", columns)
    assert shape(power, 8)[0] == 95
    high = ((0, 1, -1, -1000000), (0, 1, 2, 1000000))
    check((high,) * 8, ((0, 0, "*", 0),) * 7, 2, power, "degree limit")


def closed_forms():
    sample = ((0, 17, 2, 3), (0, 17, -2, -3)) * 2048
    edges = ((0, 0, "==", 0), (0, 0, "<", 1), (0, 1, ">", 0),
             (1, 0, "<=", 0), (1, 0, ">=", 0), (3, 1, "!=", 0), (2, 0, "*", 0))
    x = ("col", 0, 2)
    expr = ("*", ("*", ("col", 7, 2), ("col", 7, 3)), ("-", ("*", x, x), 1))
    count = len(sample)**8
    assert solve((sample,) * 8, edges, 1, expr) == ((17, count, 18 * count),)
    assert solve((sample,) * 8, edges, 2, -5) == (
        (-2, count // 2, -5 * count // 2), (2, count // 2, -5 * count // 2)
    )

    n = 2048
    increasing = tuple((i, 1, 0, 0) for i in range(n))
    expected = ((1, n * (n + 1) // 2, (n - 1) * n * (n + 1) // 6),)
    assert solve((increasing, increasing[::-1]), ((0, 0, "<=", 0),), 1,
                 ("-", ("col", 1, 0), ("col", 0, 0))) == expected


if __name__ == "__main__":
    orientation()
    small_domains()
    seeded()
    special_cases()
    closed_forms()
    print("All operators, 768 seeds, boundary cases and closed forms passed.")
