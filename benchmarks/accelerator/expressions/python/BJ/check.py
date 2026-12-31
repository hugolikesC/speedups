"""Independent exhaustive checks and closed forms for larger counts."""

import sys
from itertools import product
from math import prod
from operator import eq, ge, gt, le, lt, ne
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


OPS = ("==", "!=", "<", "<=", ">", ">=", "*")
TEST = {"==": eq, "!=": ne, "<": lt, "<=": le, ">": gt, ">=": ge}


def evaluate(node, rows):
    if type(node) is int:
        return node
    op, x, y = node
    if op == "col":
        return rows[x][y]
    a, b = evaluate(x, rows), evaluate(y, rows)
    if op == "*":
        return a * b
    return a + b if op == "+" else a - b


def oracle(tables, edges, group, expr):
    assert prod(map(len, tables)) <= 4096
    totals = {}
    for rows in product(*tables):
        for child, (parent, a, op, b) in enumerate(edges, 1):
            if op != "*" and not TEST[op](rows[parent][a], rows[child][b]):
                break
        else:
            label = rows[0][group]
            count, amount = totals.get(label, (0, 0))
            totals[label] = count + 1, amount + evaluate(expr, rows)
    return tuple((k, *totals[k]) for k in sorted(totals))


def compare(tables, edges, group, expr):
    expected = oracle(tables, edges, group, expr)
    actual = solve(tables, edges, group, expr)
    assert type(actual) is tuple
    for row in actual:
        assert type(row) is tuple and len(row) == 3
        assert all(type(x) is int for x in row) and row[1] > 0
    assert actual == expected, (tables, edges, group, expr, actual, expected)
    return actual


def orientation():
    # The parent value is on the left. The two equal child rows have distinct weights.
    parent = ((7, 1, 0, 0),)
    child = ((0, 0, 2, 0), (0, 1, 3, 1), (0, 2, 5, 1), (0, 3, 11, 2))
    expected = ((2, 8), (2, 13), (1, 11), (3, 19), (1, 2), (3, 10), (4, 21))
    for op, (count, total) in zip(OPS, expected):
        answer = compare((parent, child), ((0, 1, op, 3),), 0, ("col", 1, 2))
        assert answer == ((7, count, total),)

    # Exhaust all nonempty subsets of a three-key domain on both sides.
    subsets = [
        tuple((v, v, v + 1, v - 1) for j, v in enumerate((-1, 0, 1)) if bits & (1 << j))
        for bits in range(1, 8)
    ]
    for p, c, op in product(subsets, subsets, OPS):
        compare((p, c), ((0, 0, op, 1),), 0, ("+", ("col", 0, 2), ("col", 1, 3)))

    # Reverse the distinct-domain sizes, including missing keys and tied thresholds.
    few = (-2, -2, 0, 0, 0, 1, 1)
    many = (-1_000_000, -2, -1, 0, 1, 3, 1_000_000)
    gap = (1, 2, 3, 3, 4)
    ends = (0, 7, 7)
    for xs, ys in ((few, many), (many, few), (many, many), (many, (0, 0)),
                   (gap, ends), (ends, gap)):
        p = tuple((i, x, i - 3, 10) for i, x in enumerate(xs))
        c = tuple((i - 5, 0, y, 1) for i, y in enumerate(ys))
        for op in OPS:
            compare((p, c), ((0, 1, op, 2),), 0, ("*", ("col", 0, 2), ("col", 1, 0)))

    # Three distinct parent thresholds all admit the same two rows. Reusing
    # the child's original column after filtering would corrupt its next join.
    tables = (
        ((10, 1, 100, 2), (-20, 3, -5, -3), (10, 2, 1000, 7)),
        ((8, 9, 0, 0), (0, -3, 0, 0), (0, 3, 0, 0)),
        ((5, 0, 0, 0), (9, 8, 0, 0), (6, 0, 0, 0)),
    )
    edges = ((0, 1, ">=", 0), (1, 0, "==", 1))
    expr = ("+", ("*", ("*", ("col", 0, 2), ("col", 1, 1)), ("col", 2, 0)), 7)
    assert compare(tables, edges, 0, expr) == ((-20, 4, 28), (10, 8, 56))


def seeded(seed):
    rng = Random(seed)
    source_count = rng.randint(1, 8)
    edges = tuple(
        (rng.randrange(c), rng.randrange(4), OPS[(seed + c) % 7], rng.randrange(4))
        for c in range(1, source_count)
    )
    keys = (-1_000_000, -7, -1, 0, 0, 1, 3, 1_000_000)
    tables = []
    for i in range(source_count):
        length = rng.randint(1, 3 if source_count <= 5 else 2)
        rows = [tuple(rng.choice(keys) for _ in range(4)) for _ in range(length)]
        if seed % 2:
            # Keep at least one full witness in half the nonempty examples.
            first = [rng.randint(-8, 8) for _ in range(4)]
            if i:
                p, a, op, b = edges[i - 1]
                shift = {"<": 1, ">": -1, "!=": 1}.get(op, 0)
                first[b] = tables[p][0][a] + shift
            rows[0] = tuple(first)
        if rng.randrange(5) == 0:
            rows[-1] = rows[0]
        tables.append(tuple(rows))
    if seed % 29 == 0:
        tables[rng.randrange(source_count)] = ()

    def expression(depth):
        if not depth or rng.randrange(8) == 0:
            if rng.randrange(5) == 0:
                return rng.randint(-5, 5)
            return "col", rng.randrange(source_count), rng.randrange(4)
        left = expression(depth - 1)
        right = left if rng.randrange(5) == 0 else expression(depth - 1)
        return rng.choice(("+", "-", "*", "*")), left, right

    return tuple(tables), edges, rng.randrange(4), expression(3)


def multiply(xs):
    if len(xs) == 1:
        return xs[0]
    i = len(xs) // 2
    return "*", multiply(xs[:i]), multiply(xs[i:])


def limits():
    rows = ((1, 2, -3, 4), (-1, 2, 3, 4), (1, 2, -3, 4))
    x, y = ("col", 0, 0), ("col", 0, 2)
    assert compare((rows,), (), 1, ("*", x, y)) == ((2, 3, -9),)
    assert compare((rows,), (), 1, ("-", ("*", x, y), ("*", y, x))) == ((2, 3, 0),)
    deep = y
    for _ in range(31):
        deep = ("*", deep, y)
    assert compare((rows,), (), 1, deep) == ((2, 3, 3**33),)
    assert compare((rows, ()), ((0, 1, "*", 0),), 0, -3) == ()
    assert compare(((),), (), 1, 0) == ()

    # 64 distinct terms and correlated rows, with several children on one key.
    tables = (rows,) * 6
    edges = tuple((0, 0, op, 0) for op in (">=", "==", "<=", "!=", "*"))
    expr = multiply(tuple(("+", ("col", i, 0), ("col", i, 3)) for i in range(6)))
    compare(tables, edges, 0, expr)

    # All 48 leaves belong to the last column of the eighth table.
    last = ((0, 0, 0, -1_000_000), (0, 0, 0, 1_000_000))
    expr = multiply((("col", 7, 3),) * 48)
    compare((last,) * 8, ((0, 0, "*", 0),) * 7, 0, expr)

    # Every comparison admits half its child rows. The independent last child
    # has cancelling weights, leaving the product of the first two weights.
    root = ((-3, 0, 0, 0),) * 1024 + ((2, 0, 0, 0),) * 1024
    pairs = ((0, 1), (1, 0), (1, 0), (0, -1), (-1, 0), (0, 1), (0, 1))
    leaves = tuple(((a, 0, 0, 3),) * 512 + ((b, 0, 0, -3),) * 512 for a, b in pairs)
    edges = tuple((0, 1, op, 0) for op in OPS)
    expr = ("+", ("*", ("col", 1, 3), ("col", 2, 3)), ("col", 7, 3))
    count = 1024**2 * 512**6
    assert count > 2**64
    assert solve((root,) + leaves, edges, 0, expr) == ((-3, count, 9 * count), (2, count, 9 * count))


if __name__ == "__main__":
    orientation()
    limits()
    for seed in range(600):
        compare(*seeded(seed))
    print("Orientation, limits and 600 seeded comparisons passed")
