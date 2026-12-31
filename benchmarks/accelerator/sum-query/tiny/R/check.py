"""Independent small Cartesian products and direct expression evaluation."""

from itertools import product
from math import prod
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tiny import solve


def accepts(a, op, b):
    if op == "*":
        return True
    if op == "==":
        return b == a
    if op == "!=":
        return b != a
    if op == "<":
        return b > a
    if op == "<=":
        return b >= a
    if op == ">":
        return b < a
    assert op == ">="
    return b <= a


def evaluate(node, selection):
    if isinstance(node, int):
        return node
    sign, first, second = node
    if sign == "col":
        return selection[first][second]
    x = evaluate(first, selection)
    y = evaluate(second, selection)
    if sign == "+":
        return x + y
    if sign == "-":
        return x - y
    assert sign == "*"
    return x * y


def check(tables, edges, expr, known=None):
    assert 1 <= len(tables) <= 8 and len(tables) == len(edges) + 1
    assert max(map(len, tables)) <= 128 and prod(map(len, tables)) <= 4096
    expected = 0
    for chosen in product(*tables):
        for i, (p, a, op, b) in enumerate(edges, 1):
            if not accepts(chosen[p][a], op, chosen[i][b]):
                break
        else:
            expected += evaluate(expr, chosen)
    if known is not None:
        assert expected == known
    got = solve(tables, edges, expr)
    assert type(got) is int and got == expected, (tables, edges, expr, got, expected)


def examples(ops):
    left = ("col", 0, 1)
    right = ("col", 1, 2)
    cell = (1, -2, 3, 1)
    for op in ops:
        edge = ((0, 0, op, 3),)
        for width, height in ((1, 1), (3, 1), (6, 2), (5, 3), (5, 4), (8, 8), (8, 9)):
            table = tuple((i % 4 - 2, 2 - i, 3, -1) for i in range(width))
            other = tuple((5, 0, j % 4 - 3, j % 4 - 2) for j in range(height))
            for expr in (0, 1, -7, left, right, ("*", left, right),
                         ("-", right, left), ("-", left, right),
                         ("+", left, right), ("+", right, left),
                         ("*", ("+", left, right), ("-", left, right)),
                         ("*", right, ("-", right, 1)), ("+", -4, 5)):
                check((table, other), edge, expr)
        # All placements of duplicate keys with different, possibly cancelling weights.
        boundary = ((-1, 4, 0, 0), (0, 3, 0, 0), (1, -2, 0, 0), (2, 1, 0, 0))
        for keys in ((0, 0, 0), (0, 0, 1), (0, 1, 0), (0, 1, 1)):
            children = tuple((0, 0, v, k) for v, k in zip((3, -3, 5), keys))
            check((boundary, children), edge, ("*", left, right))
            check((boundary, children), edge, 1)
        check(((cell,), (cell,), (cell,)), ((0, 0, op, 3), (0, 1, op, 2)), left)
        check(((cell,), (), (cell,)), ((0, 0, op, 3), (1, 0, op, 2)), left, 0)

    # Opposite values in two rows never pair with each other in a square.
    signed = ((0, 0, -3, 0), (0, 0, 3, 0))
    check(((cell,) * 3, signed), ((0, 0, "*", 0),), ("*", right, right), 54)
    check(((cell,) * 3, signed), ((0, 0, "*", 0),), right, 0)
    check(((cell,) * 2, (cell,) * 3), ((0, 0, "==", 3),), left, -12)
    check(((cell,) * 2, (cell,) * 3), ((0, 0, "!=", 3),), -9, 0)

    # A shared parent with two children and a disconnected component.
    tables = ((cell,) * 2, signed, signed, (cell,) * 3, signed)
    edges = ((0, 0, ">", 3), (0, 1, "<=", 2), (1, 2, "*", 1), (3, 1, "<", 3))
    mixed = ("-", ("col", 2, 2), ("col", 4, 2))
    check(tables, edges, ("*", mixed, right))
    check(tables, edges, ("-", mixed, mixed), 0)
    check(tables, edges, ("*", ("+", left, 3), ("*", right, right)))

    # Six independent sums give 64 distributed terms.
    expr = 1
    for i in range(6):
        expr = ("*", expr, ("+", ("col", i, 1), ("col", i + 1, 2)))
    check(((cell, cell),) * 8, ((0, 0, "*", 0),) * 7, expr, 256)

    # A balanced group of 48 leaves gives 95 nodes.
    nodes = [left, right] * 24
    while len(nodes) > 1:
        nodes = [("*", nodes[j], nodes[j + 1]) for j in range(0, len(nodes) - 1, 2)] + (
            nodes[-1:] if len(nodes) % 2 else [])
    big = (0, -1000000, 1000000, 0)
    check(((big,) * 2, (big,) * 3), ((0, 0, "==", 0),), nodes[0], 6 * 10**288)
    chain = left
    for _ in range(31):
        chain = ("-", chain, -1)
    check(((cell,) * 2,), (), chain, 58)
    check(((cell,) * 32, (cell,) * 128), ((0, 0, ">=", 3),), ("+", left, right), 4096)


def all_matching(ops):
    # Assign each child a key which satisfies the edge on every physical row.
    # Vary non-key fields to expose misalignment, including across sibling branches.
    delta = {"*": 5, "==": 0, "!=": -2, ">": -1, "<": 1, ">=": 0, "<=": 0}
    for shift in range(len(ops)):
        keys = [0]
        edges = []
        for i, p in enumerate((0, 0, 1, 1, 2, 4, 3)):
            op = ops[(shift + i) % len(ops)]
            keys.append(keys[p] + delta[op])
            edges.append((p, 0, op, 0))
        tables = tuple(((k, i - 3, i + 1, -i), (k, 4 - i, 1 - i, i + 2))
                       for i, k in enumerate(keys))
        edges = tuple(edges)
        check(tables, edges, -3, -768)
        weights = 1
        for i in range(len(tables)):
            part = ("+", ("col", i, 1), ("col", i, 2)) if i < 6 else ("col", i, 3)
            weights = ("*", weights, part)
        check(tables, edges, weights)
        x, y, z = ("col", 7, 2), ("col", 6, 1), ("col", 4, 3)
        check(tables, edges, ("*", ("+", x, y), ("-", z, x)))


def randomized(ops):
    rng = Random(527610)
    for trial in range(640):
        n = rng.randint(1, 8)
        capacity = 96
        tables = []
        for i in range(n):
            width = rng.randint(1, min(5, capacity))
            capacity //= width
            rows = tuple(tuple(rng.randint(-3, 3) for _ in range(4)) for _ in range(width))
            tables.append(rows if rng.randrange(7) else (rows[0],) * width)
        if trial % 31 == 0:
            tables[rng.randrange(n)] = ()
        edges = tuple((rng.randrange(i), rng.randrange(4), rng.choice(ops), rng.randrange(4))
                      for i in range(1, n))

        def tree(depth):
            if not depth or rng.randrange(5) == 0:
                return (("col", rng.randrange(n), rng.randrange(4))
                        if rng.randrange(4) else rng.randint(-3, 3))
            return (rng.choice(("+", "-", "*")), tree(depth - 1), tree(depth - 1))

        expr = tree(3)
        if trial % 4 == 0:
            expr = 1
            for _ in range(rng.randint(1, 5)):
                col = ("col", rng.randrange(n), rng.randrange(4))
                expr = ("*", expr, ("-", col, rng.randint(-2, 2)))
        elif trial % 4 == 1:
            expr = ("-", expr, expr)
        check(tuple(tables), edges, expr)


if __name__ == "__main__":
    operations = ("==", "!=", "<", "<=", ">", ">=", "*")
    examples(operations)
    all_matching(operations)
    randomized(operations)
    print("Passed focused cases and 640 deterministic random comparisons.")
