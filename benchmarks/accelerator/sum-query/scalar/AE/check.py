"""Direct enumeration on tiny inputs and identities on large ones."""

import sys
from itertools import product
from math import prod
from operator import eq, ge, gt, le, lt, ne
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


COMPARE = {"<": lt, "<=": le, ">": gt, ">=": ge, "==": eq, "!=": ne,
           "*": lambda a, b: True}


def value(node, rows):
    if type(node) is int:
        return node
    op, a, b = node
    if op == "col":
        return rows[a][b]
    left = value(a, rows)
    right = value(b, rows)
    if op == "*":
        return left * right
    if op == "+":
        return left + right
    assert op == "-"
    return left - right


def verify(tables, edges, expr):
    assert prod(map(len, tables)) <= 4096
    expected = 0
    for selected in product(*tables):
        for i, (p, a, op, b) in enumerate(edges, 1):
            if not COMPARE[op](selected[p][a], selected[i][b]):
                break
        else:
            expected += value(expr, selected)
    result = solve(tables, edges, expr)
    assert type(result) is int and result == expected, (tables, edges, expr, result, expected)
    return result


def col(i, k):
    return "col", i, k


def multiply(items):
    if len(items) == 1:
        return items[0]
    m = len(items) // 2
    return "*", multiply(items[:m]), multiply(items[m:])


def orientations():
    left = ((0, 2, 1, -1),)
    right = ((0, 0, 10, 2), (1, 0, 1, 1), (5, 0, 20, 2), (7, 0, 100, 3))
    for op, reverse, answer in (
        ("==", "==", 30), ("!=", "!=", 101), ("<", ">", 100),
        ("<=", ">=", 130), (">", "<", 1), (">=", "<=", 31), ("*", "*", 131)
    ):
        assert verify((left, right), ((0, 1, op, 3),), col(1, 2)) == answer
        assert verify((right, left), ((0, 3, reverse, 1),), col(0, 2)) == answer
        for row in right:
            verify((left, (row,)), ((0, 1, op, 3),), ("-", col(0, 2), col(1, 2)))
        for inner in COMPARE:
            expr = ("*", ("+", col(1, 0), col(0, 1)), ("-", col(2, 2), col(1, 3)))
            edges = ((0, 1, op, 3), (1, 0, inner, 2))
            tables = (right, right, right)
            expected = verify(tables, edges, expr)
            assert verify((right, right[::-1], right), edges, expr) == expected


def projections():
    a = ((0, 5, 2, -2), (1, -3, 1, 5), (0, 7, 3, -1))
    b = ((0, -2, 1, 4), (0, 2, 3, 2), (1, 0, 5, -4))
    edge = ((0, 0, "==", 0),)
    # Slot zero cancels at every key, but the other terms still need counts.
    x = ("*", col(0, 1), col(1, 1))
    assert verify((a, b), edge, ("+", x, col(0, 2))) == 11
    assert verify((a, b), edge, x) == 0
    # One total can be zero while its non-equal complements remain nonzero.
    assert verify((a, (b[0], (1, 2, 0, 0))), ((0, 0, "!=", 0),), x) == 30
    # Constant and varying branches plus several mixtures of the same two fields.
    y, z = col(1, 1), col(1, 2)
    terms = [("*", col(0, k), ("+", y, ("*", k, z))) for k in (1, 2, 3)]
    expr = ("+", terms[0], ("+", terms[1], terms[2]))
    verify((a, b), edge, expr)
    verify((a, b), edge, ("+", col(1, 3), ("*", -3, col(1, 3))))
    verify((a, b), edge, ("-", col(1, 0), col(0, 0)))
    verify((a, b), edge, ("*", ("+", col(0, 2), 1), col(1, 2)))
    verify((a, (), b), (edge[0], (1, 0, "*", 0)), 23)
    # 64 terms through an equality chain, a sibling and detached subtrees.
    tables = (a, b, a, b, a, b, a, b)
    edges = ((0, 0, "==", 0), (1, 0, "==", 0), (0, 1, ">=", 1),
             (1, 0, "*", 0), (4, 3, "!=", 3), (4, 1, "<", 2), (2, 1, "*", 2))
    formula = multiply(tuple(("+", col(i, 1), col(i + 1, 2)) for i in range(6)))
    verify((a[:2],) + tables[1:-1] + (b[:2],), edges, formula)
    verify((a, b, a, b), edges[:3], ("-", col(2, 0), col(0, 0)))
    verify((b,), (), ("*", col(0, 1), col(0, 1)))
    # The omitted relations have unequal sizes and include duplicate rows.
    free = ((0, 0, "*", 3), (1, 0, "*", 0))
    bags = (a, b[:1] * 2, b + b[:1])
    assert verify(bags, free, -3) == -72
    assert verify(bags, free, col(1, 1)) == -48
    assert verify(bags, free, col(2, 2)) == 60
    assert verify((a, (), b), free, col(1, 2)) == 0
    # Several descendants must all see their parent's eventual sort order.
    branch = ((0, 1, "<=", 2), (1, 2, ">", 1), (1, 0, "!=", 0),
              (2, 1, "*", 0), (2, 0, "<", 2))
    cost = ("+", ("*", col(3, 1), col(5, 3)), ("*", col(4, 0), col(1, 2)))
    verify((a, b, a, b, a, b), branch, cost)


def seeded(seed):
    rng = Random(seed)
    n = rng.randint(1, 8)
    edges = []
    tables = []
    limit = 4096
    for i in range(n):
        row = [rng.randint(-3, 3) for _ in range(4)]
        if i:
            p = rng.randrange(i)
            a, b = rng.randrange(4), rng.randrange(4)
            op = rng.choice(tuple(COMPARE))
            edges.append((p, a, op, b))
            if seed % 3 and op != "*":
                # Keep a complete witness on many seeds without restricting other rows.
                delta = 1 if op in ("<", "!=") else -1 if op == ">" else 0
                row[b] = tables[p][0][a] + delta
        rows = [tuple(row)]
        size = min(limit, rng.choice((1, 2, 2, 3)))
        limit //= size
        for _ in range(1, size):
            if rng.randrange(4) == 0:
                rows.append(rng.choice(rows))
            else:
                pool = (-1_000_000, -2, 0, 0, 3, 1_000_000)
                rows.append(tuple(rng.choice(pool) for _ in range(4)))
        tables.append(rows)
    for rows in tables:
        rng.shuffle(rows)
    if seed % 31 == 0:
        rng.choice(tables).clear()

    def tree(leaves):
        if leaves == 1:
            if rng.randrange(5) == 0:
                return rng.choice((-3, -1, 0, 2, 1_000_000))
            return col(rng.randrange(n), rng.randrange(4))
        split = rng.randrange(1, leaves)
        return rng.choice(("*", "*", "+", "-")), tree(split), tree(leaves - split)

    expr = tree(rng.randint(1, 11))
    if seed % 9 == 0:
        piece = tree(4)
        expr = ("*" if seed % 2 else "-", piece, piece)
    verify(tuple(map(tuple, tables)), tuple(edges), expr)


def large():
    # Every tuple of rows satisfies the edges. The final field has mean zero
    # and mean square m squared, independently across the eight positions.
    m = 1_000_000
    rows = ((0, m, -m, m), (0, m, -m, -m)) * 256
    tables = (rows,) * 8
    edges = ((0, 0, "==", 0), (0, 0, "<", 1), (1, 2, "<=", 2),
             (3, 1, ">", 0), (1, 0, ">=", 2), (2, 1, "!=", 0), (5, 2, "*", 1))
    independent = tuple((i, 1, "*", 1) for i in range(7))
    count = 512 ** 8
    difference = ("-", col(6, 3), col(7, 3))
    square = ("*", difference, difference)
    high = multiply((col(7, 3),) * 48)
    for shape in (edges, independent):
        for expr, expected in ((-7, -7 * count), (col(5, 2), -m * count),
                               (square, 2 * m * m * count),
                               (high, m ** 48 * count), (col(4, 3), 0)):
            got = solve(tables, shape, expr)
            assert type(got) is int and got == expected


if __name__ == "__main__":
    orientations()
    projections()
    large()
    for seed in range(1024):
        seeded(seed)
    print("Passed orientation, projection, large analytical and 1024 seeded checks.")
