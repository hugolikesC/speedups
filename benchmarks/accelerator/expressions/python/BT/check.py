"""Exhaust tiny inputs independently and check large formulas by hand."""

from itertools import product
from math import prod
from operator import add, eq, ge, gt, le, lt, mul, ne, sub
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


TESTS = {"==": eq, "<": lt, "<=": le, ">": gt, ">=": ge, "!=": ne, "*": lambda a, b: True}
ARITH = {"+": add, "-": sub, "*": mul}


def col(i, k):
    return "col", i, k


def direct(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    return ARITH[op](direct(a, rows), direct(b, rows))


def oracle(tables, edges, group, expr):
    assert prod(map(len, tables)) <= 4096
    sums = {}
    for chosen in product(*tables):
        if all(TESTS[op](chosen[p][a], chosen[i][b])
               for i, (p, a, op, b) in enumerate(edges, 1)):
            label = chosen[0][group]
            count, score = sums.get(label, (0, 0))
            sums[label] = count + 1, score + direct(expr, chosen)
    return tuple((k, *sums[k]) for k in sorted(sums))


def compare(tables, edges, group, expr):
    assert 1 <= len(tables) <= 8 and type(group) is int and 0 <= group <= 3
    assert len(edges) == len(tables) - 1
    assert all(type(x) is int and abs(x) <= 1_000_000 for t in tables for row in t for x in row)
    for child, (p, a, op, b) in enumerate(edges, 1):
        assert 0 <= p < child and 0 <= a <= 3 and 0 <= b <= 3 and op in TESTS
    expected = oracle(tables, edges, group, expr)
    answer = solve(tables, edges, group, expr)
    assert type(answer) is tuple and len(answer) == len(expected)
    for record in answer:
        assert type(record) is tuple and len(record) == 3
        assert all(type(x) is int for x in record) and record[1] > 0
    assert answer == expected, (tables, edges, group, expr, answer, expected)
    return answer


def orientations():
    tables = (((0, 2, 0, -77),), tuple((i, 1, 0, 0) for i in (3, 2, 1, 2)))
    answers = {
        "==": (2, 4), "<": (1, 3), "<=": (3, 7), ">": (1, 1),
        ">=": (3, 5), "!=": (2, 4), "*": (4, 8),
    }
    for op, pair in answers.items():
        result = compare(tables, ((0, 1, op, 0),), 3, col(1, 0))
        assert result == ((-77, *pair),)
    bounds = tuple((0, i, 0, i) for i in (-1_000_000, 1, 4, 8, 1_000_000))
    for op in TESTS:
        compare((bounds, tables[1]), ((0, 1, op, 0),), 3, ("-", col(1, 0), col(0, 1)))


def examples():
    x, y, z = col(0, 0), col(1, 2), col(2, 1)
    root = ((2, 0, 1, 9), (-2, 0, 1, 9), (1, 1, 2, -8))
    child = ((0, 2, 3, 0), (0, 2, -3, 0), (1, 1, 4, 1))
    assert compare((root,), (), 3, x) == ((-8, 1, 1), (9, 2, 0))
    assert compare((root, child), ((0, 1, "==", 0),), 3, ("*", x, y)) == (
        (-8, 1, 4), (9, 4, 0)
    )
    assert compare((root, ()), ((0, 3, "*", 2),), 2, 17) == ()
    assert compare(((),), (), 1, -5) == ()
    assert compare((root, child), ((0, 1, ">", 1),), 0, 4) == ()
    edges = ((0, 1, "*", 0), (1, 0, "==", 1), (0, 3, ">=", 3))
    tables = (root, child, root, child)
    for expr in (0, -7, y, ("-", y, y), ("*", ("+", x, y), ("-", y, z))):
        compare(tables, edges, 1, expr)

    # Six binary sums expand to 64 terms, with shared and repeated fields.
    expr = 1
    for i in range(6):
        expr = ("*", expr, ("+", col(i % 4, i % 3), col((i + 1) % 4, 2)))
    compare(tables, edges, 3, expr)
    compare(tables, ((0, 1, "==", 0), (1, 0, "==", 1), (0, 2, "!=", 3)), 1, expr)
    # Three exterior coefficients share only two local products.
    mixed = 0
    for i in range(1, 4):
        inner = ("+", y, ("*", i, col(1, 1)))
        mixed = ("+", mixed, ("*", col(0, i), inner))
    compare((root, child), ((0, 1, "==", 0),), 3, mixed)
    # Uniform counts can accompany varying totals, including one off-centre change.
    many = tuple((i, 0, 0, 0) for i in range(5))
    altered = tuple((i, 3 if i == 1 else 1, 0, 0) for i in range(5))
    compare((many, altered), ((0, 0, "==", 0),), 0, col(1, 1))
    deep = x
    for _ in range(31):
        deep = ("-", 5, deep)
    compare((root,), (), 0, deep)


def mixed_edges():
    tables = (
        ((1, 0, 2, 1), (0, 1, -1, -4), (2, 1, 1, 1), (-1, -1, 2, -4)),
        ((0, 1, 2, 0), (1, 0, 3, 2), (1, 0, -3, -1), (2, -1, 4, 1)),
        ((0, -1, 1, 3), (1, 0, -2, 9), (-2, 1, 0, 0), (-2, 1, 0, 0)),
    )
    x, y, z = col(0, 2), col(1, 2), col(2, 3)
    left = ("+", ("*", x, y), ("-", z, 3))
    right = ("-", ("+", x, y), ("*", col(1, 0), col(2, 1)))
    expr = ("+", 7, ("*", left, right))
    for first, second in product(TESTS, repeat=2):
        for parent in (0, 1):
            edges = ((0, 0, first, 0), (parent, 1, second, 1))
            compare(tables, edges, 3, expr)


def seeded():
    for seed in range(448):
        rng = Random(seed)
        count = 1 + seed % 7
        ops = tuple(TESTS)
        edges = tuple((rng.randrange(i), rng.randrange(4), ops[(seed // 7 + i) % 7],
                       rng.randrange(4)) for i in range(1, count))
        pool = ((-1, 0, 1), (-1_000_000, 0, 1_000_000), (0, 0, 0, 2, 3))[seed % 3]
        tables = []
        for i in range(count):
            rows = [tuple(rng.choice(pool) for _ in range(4)) for _ in range(rng.randint(1, 3))]
            if seed % 2 == 0:
                # One common witness. Increasing and decreasing keys support strict edges.
                if i == 0:
                    rows[0] = (0, 0, 0, 0)
                else:
                    parent, a, op, b = edges[i - 1]
                    pivot = tables[parent][0][a]
                    row = [0, 0, 0, 0]
                    row[b] = pivot + {"<": 1, ">": -1, "!=": 1}.get(op, 0)
                    rows[0] = tuple(row)
            if len(rows) > 1 and rng.randrange(3) == 0:
                rows[-1] = rows[0]
            tables.append(tuple(rows))
        if seed % 23 == 0:
            tables[rng.randrange(count)] = ()

        def draw(depth):
            if not depth or rng.randrange(6) == 0:
                if rng.randrange(5) == 0:
                    return rng.choice(pool)
                return col(rng.randrange(count), rng.randrange(4))
            left = draw(depth - 1)
            right = left if rng.randrange(6) == 0 else draw(depth - 1)
            return rng.choice(("+", "-", "*", "*")), left, right

        expr = draw(3)
        group = rng.randrange(4)
        compare(tuple(tables), edges, group, expr)
        compare(tuple(tuple(reversed(t)) for t in tables), edges, group, expr)


def large():
    n = 1024
    tables = tuple(((i, 7, -i, -1_000_000),) * n for i in range(8))
    edges = (
        (0, 1, "==", 1), (0, 0, "<", 0), (1, 0, "!=", 0), (2, 3, "*", 1),
        (4, 1, ">=", 1), (4, 2, ">", 2), (6, 0, "<=", 0),
    )
    count = n**8
    assert count > 2**64
    power = col(7, 3)
    for _ in range(4):
        power = ("*", power, power)
    expr = ("*", power, ("*", power, power))
    assert solve(tables, edges, 2, expr) == ((0, count, count * 1_000_000**48),)
    assert solve(tables, edges, 2, -3) == ((0, count, -3 * count),)

    # Independent choices with a signed zero sum still contribute every row.
    table = ((2, 0, 0, 8), (-2, 0, 0, 8)) * (n // 2)
    free = ((0, 0, "*", 0),) * 7
    assert solve((table,) * 8, free, 3, col(4, 0)) == ((8, count, 0),)
    assert solve((table,) * 8, free, 3, ("*", col(4, 0), col(4, 0))) == ((8, count, 4 * count),)


if __name__ == "__main__":
    orientations()
    examples()
    mixed_edges()
    seeded()
    large()
    print("Passed hand checks, 98 edge pairs, 448 seeded trees in both orders and large checks")
