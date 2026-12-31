"""Direct checks on small joins and closed forms beyond machine integers."""

import operator
import random
import sys
from itertools import product
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


OPS = {"==": operator.eq, "!=": operator.ne, "<": operator.lt, "<=": operator.le,
       ">": operator.gt, ">=": operator.ge, "*": lambda a, b: True}


def evaluate(expr, chosen):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return chosen[a][b]
    left, right = evaluate(a, chosen), evaluate(b, chosen)
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    return left * right


def brute(tables, edges, group, expr):
    assert prod(max(1, len(t)) for t in tables) <= 4096
    totals = {}
    for rows in product(*tables):
        for i, (p, a, op, b) in enumerate(edges, 1):
            if not OPS[op](rows[p][a], rows[i][b]):
                break
        else:
            key = rows[0][group]
            count, value = totals.get(key, (0, 0))
            totals[key] = count + 1, value + evaluate(expr, rows)
    return tuple((key, *totals[key]) for key in sorted(totals))


def verify(tables, edges, group, expr, expected=None):
    if expected is None:
        expected = brute(tables, edges, group, expr)
    result = solve(tables, edges, group, expr)
    assert type(result) is tuple
    for row in result:
        assert type(row) is tuple and len(row) == 3
        assert all(type(v) is int for v in row) and row[1] > 0
    assert result == expected, (edges, group, expr, result, expected)


def tree(op, operands):
    if len(operands) == 1:
        return operands[0]
    mid = len(operands) // 2
    return op, tree(op, operands[:mid]), tree(op, operands[mid:])


def boundaries():
    parents = tuple((q, 0, 0, 0) for q in (2, 0, -2))
    children = ((0, 7, 1, 0), (0, 3, 0, 0), (0, 2, -1, 0), (0, -3, 0, 0))
    expected = {
        "==": ((0, 2, 0),),
        "!=": ((-2, 4, 9), (0, 2, 9), (2, 4, 9)),
        "<": ((-2, 4, 9), (0, 1, 7)),
        "<=": ((-2, 4, 9), (0, 3, 7)),
        ">": ((0, 1, 2), (2, 4, 9)),
        ">=": ((0, 3, 2), (2, 4, 9)),
        "*": ((-2, 4, 9), (0, 4, 9), (2, 4, 9)),
    }
    for op in OPS:
        verify((parents, children), ((0, 0, op, 2),), 0, ("col", 1, 1), expected[op])

    # Switch the smaller key domain, stress ties and exercise constant gates.
    sets = ((-4,), (1, 1), (-3, -2), (2, 4), (2, 1, -2, 1), (-3, -2, 0, 1, 4))
    for p, q, op in product(sets, sets, OPS):
        a = tuple((i - 1, v, 3, i % 2) for i, v in enumerate(p))
        b = tuple((v, 1, -v, 3 - i) for i, v in enumerate(q))
        x, y = ("col", 0, 0), ("col", 1, 3)
        verify((a, b), ((0, 1, op, 0),), 3, ("*", ("-", x, y), ("+", x, y)))

    # Exactly half the larger side fails equality. Those missing keys
    # must instead select every row under !=. The strict ordered tests
    # also put half the ranks beyond one end of the usable prefix table.
    few = ((1, -1, -5, 0), (2, 1, 3, 0))
    many = ((1, -2, 8, 0), (2, 1, -3, 0), (3, -1, 0, 0), (4, 0, 2, 0))
    for a, b in ((many, few), (few, many)):
        for op in OPS:
            verify((a, b), ((0, 1, op, 1),), 0, ("*", ("col", 0, 2), ("col", 1, 2)))
    verify((many, few), ((0, 1, "!=", 1),), 0, ("col", 1, 2),
           ((1, 2, -2), (2, 1, -5), (3, 1, 3), (4, 2, -2)))

    # All 64 distributed terms, including reuse down multiple branches.
    tables = tuple(((i + 1, 1, 0, 0), (-2, 3, 1, 1), (0, -1, 2, 1)) for i in range(6))
    edges = ((0, 2, "<=", 2), (0, 3, "==", 3), (1, 3, "!=", 2),
             (1, 2, ">", 2), (2, 1, "*", 2))
    terms = [("+", ("col", i, 0), ("col", i, 1)) for i in range(6)]
    verify(tables, edges, 3, tree("*", terms))
    verify(tables, edges, 3, tree("*", [("col", 5, 1)] * 48))
    verify(((),), (), 0, 7)


def components():
    # The root compares a constant with a nonconstant key. This cuts off
    # one connected branch but still filters it. A free child of that
    # branch has its own nontrivial comparison. Retain all multiplicities.
    tables = (
        ((-2, 4, 0, 1), (1, 4, 5, 9), (-2, 4, 0, 1)),
        ((2, 1, 0, 2), (7, 2, 1, 3), (3, 2, 4, -3)),
        ((1, 8, 1, 0), (2, 5, 2, 0), (1, 6, 3, 0)),
        ((0, 1, -3, 1), (5, -3, 6, 2)),
        ((1, 2, 7, 3), (1, -2, 8, 1), (1, 1, -5, 0)),
    )
    x, y, z, a, b = (("col", i, 2) for i in range(5))
    expr = ("+", 11, ("*", ("+", x, y), ("-", ("*", z, a), ("*", b, y))))
    for op1, op2 in product(OPS, repeat=2):
        edges = ((0, 1, ">", 0), (1, 1, op1, 0), (1, 3, "*", 1), (3, 0, op2, 3))
        verify(tables, edges, 0, expr)
        verify(tables, edges, 1, ("-", expr, expr))

    # The second edge removes nonadjacent root positions after the third
    # edge is planned. The first then sees a constant and filters its own
    # rows, which already have a selector from the fourth edge.
    tables = (
        ((3, 2, 8, 0), (-1, 1, 4, 0), (0, 2, 2, 0), (1, 1, 4, 0), (3, 2, 8, 0)),
        ((8, 7, 2, 1), (2, 8, 3, 1), (3, 7, 4, 2)),
        ((1, 0, 5, 0), (1, 0, -3, 0)),
        ((-2, 0, 1, 0), (0, 0, 0, 0), (2, 0, -4, 0)),
        ((7, 1, 3, 2), (8, 0, 8, 7), (7, 0, -3, 2)),
    )
    for op1, op2 in product(OPS, repeat=2):
        edges = ((0, 2, ">=", 0), (0, 1, "==", 0), (0, 0, op1, 0), (1, 1, op2, 0))
        verify(tables, edges, 0, expr)


def large():
    # At parent 0 the <= child has weight sum 1+3-4 = 0.
    # At parent 1 the seven leaf sums per copy are 3,-5,-4,-1,-1,2,-2.
    n = 1024
    root = ((1, -3, 0, 0), (0, 5, 0, 0)) * n
    child = ((2, -4, 0, 0), (0, 1, 0, 0), (-1, -2, 0, 0), (1, 3, 0, 0)) * n
    edges = tuple((0, 0, op, 0) for op in OPS)
    expr = tree("*", [("col", i, 1) for i in range(8)])
    count = 144 * n**8
    verify((root,) + (child,) * 7, edges, 0, expr,
           ((0, count, 0), (1, count, 720 * n**8)))
    repeated = ((-7, 0, 5, 2),) * n
    edges = ((0, 1, "*", 3),) * 7
    verify((repeated,) * 8, edges, 0, -23, ((-7, n**8, -23 * n**8),))

    # Sixteen reused projections exceed the vector cache at this parent size.
    # The four factors sum powers 0..15, giving 16, 65535, 0 and 1.
    a, b = (0, 2, 0, 0), (1, -2, 0, 0)
    root = (a, b) * 4096 + (a,)
    child = ((0, 1, 0, 0), (0, 2, 0, 0), (1, -1, 0, 0), (1, 0, 0, 0))
    x, z = ("col", 0, 1), ("col", 1, 1)
    factors = [("+", 1, tree("*", [z] * j)) for j in (1, 2, 4, 8)]
    expr = ("*", ("+", 1, x), tree("*", factors))
    verify((root, child), ((0, 0, "==", 0),), 0, expr,
           ((0, 8194, 4097 * 3 * 65551), (1, 8192, -4096)))


def random_case(seed):
    rng = random.Random(seed)
    count = rng.randrange(1, 9)
    size_limit = 3 if count <= 6 else 2
    planted = seed % 2 == 0
    domain = (-3, -1, 0, 1, 4) if planted else (-1000000, -1, 0, 1, 1000000)
    edges, tables = [], []
    for i in range(count):
        rows = []
        for _ in range(rng.randint(1, size_limit)):
            if rows and rng.randrange(4) == 0:
                rows.append(rng.choice(rows))
            else:
                row = [rng.choice(domain) for _ in range(4)]
                if rng.randrange(2):
                    row[3] = -row[0]
                rows.append(tuple(row))
        if i:
            p, a, b = rng.randrange(i), rng.randrange(4), rng.randrange(4)
            op = rng.choice(tuple(OPS))
            edges.append((p, a, op, b))
            if planted and op != "*":
                row = list(rows[0])
                row[b] = tables[p][0][a] + {"<": 1, ">": -1, "!=": 1}.get(op, 0)
                rows[0] = tuple(row)
        tables.append(tuple(rows))
    if seed % 23 == 0:
        tables[rng.randrange(count)] = ()

    def formula(depth):
        if depth and rng.randrange(5):
            return rng.choice(("+", "-", "*", "*")), formula(depth - 1), formula(depth - 1)
        if rng.randrange(4):
            return "col", rng.randrange(count), rng.randrange(4)
        return rng.choice(domain)

    x = ("col", rng.randrange(count), rng.randrange(4))
    if seed % 9 == 0:
        expr = ("-", ("*", x, x), ("*", x, x))
    elif seed % 9 == 1:
        expr = rng.choice(domain)
    elif seed % 9 == 2:
        expr = x
    elif seed % 9 == 3:
        expr = ("*", ("*", x, x), formula(2))
    else:
        expr = formula(3)
    verify(tuple(tables), tuple(edges), rng.randrange(4), expr)


if __name__ == "__main__":
    boundaries()
    components()
    large()
    for seed in range(640):
        random_case(seed)
    print("All operators, large closed forms and 640 random comparisons passed.")
