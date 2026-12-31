"""Independent tiny enumeration and analytical checks for scalar joins."""

import operator
import sys
from itertools import product
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


RELATIONS = {"==": operator.eq, "!=": operator.ne, "<": operator.lt,
             "<=": operator.le, ">": operator.gt, ">=": operator.ge}
REVERSE = {"==": "==", "!=": "!=", "<": ">", "<=": ">=", ">": "<", ">=": "<="}
ARITHMETIC = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def scalar(expr, rows):
    if type(expr) is int:
        return expr
    op, left, right = expr
    if op == "col":
        return rows[left][right]
    return ARITHMETIC[op](scalar(left, rows), scalar(right, rows))


def exhaustive(tables, edges, expr):
    answer = 0
    for rows in product(*tables):
        for i, (p, a, op, b) in enumerate(edges, 1):
            if op != "*" and not RELATIONS[op](rows[p][a], rows[i][b]):
                break
        else:
            answer += scalar(expr, rows)
    return answer


def verify(tables, edges, expr, expected=None):
    if expected is None:
        expected = exhaustive(tables, edges, expr)
    actual = solve(tables, edges, expr)
    assert type(actual) is int and actual == expected, (tables, edges, expr, actual, expected)
    return actual


def col(i, j=0):
    return ("col", i, j)


def tree(op, items):
    if len(items) == 1:
        return items[0]
    n = len(items) // 2
    return op, tree(op, items[:n]), tree(op, items[n:])


def comparisons():
    left = ((-2, 1, 0, 5), (1, 2, 1, -3), (0, 2, 2, 1), (1, 2, 1, -3))
    right = ((0, 4, 1, 9), (1, -7, 2, 2), (3, 6, -1, 8), (1, 0, 2, 4))
    for op in RELATIONS:
        forward = ("*", ("-", col(0, 1), col(1, 1)), ("+", col(0, 3), col(1, 2)))
        backward = ("*", ("-", col(1, 1), col(0, 1)), ("+", col(1, 3), col(0, 2)))
        answer = verify((left, right), ((0, 0, op, 2),), forward)
        assert verify((right, left), ((0, 2, REVERSE[op], 0),), backward) == answer
        for length in (1, 63, 64, 77):
            parents = tuple((i % 4 - 2 if i < 40 else i, i, 3, -4) for i in range(length))
            for expr in (1, col(1, 3), ("-", col(0, 2), col(1, 3))):
                verify((parents, right), ((0, 0, op, 2),), expr)
        for threshold in (-8, 1, 9):
            parents = ((threshold, 1, 2, 0),) * 3
            verify((parents, right), ((0, 0, op, 2),), forward)


def special():
    rows = ((1, -4, 2, 1), (1, 4, -2, 1), (-2, 7, 3, 1))
    assert verify((rows,), (), ("*", col(0, 1), col(0, 2))) == 5
    for hole in range(4):
        tables = tuple(() if j == hole else rows for j in range(4))
        verify(tables, ((0, 0, "*", 0), (1, 0, "!=", 0), (1, 0, "<=", 0)), -7)
    verify((rows,) * 4, ((0, 0, "==", 0), (1, 0, "==", 0), (2, 0, "==", 0)),
           ("*", ("-", col(0), col(3)), col(1, 1)))
    # A signed subtotal can vanish across keys while still mattering by key.
    signed = ((1, 4, 1, 0), (2, -4, 1, 0))
    verify((signed, signed), ((0, 0, "==", 0),), ("*", col(0, 1), col(1, 1)), 32)
    branch = ("+", col(0, 1), ("*", col(1, 1), col(1, 1)))
    # One row per key, repeated parent keys, and equal bucket counts with
    # a missing key must all give the same answers as a direct enumeration.
    for parents in (signed, signed + signed):
        for children in (signed[::-1], signed[:1] * 2):
            verify((parents, children), ((0, 0, "==", 0),), branch)
        verify((parents, rows), ((0, 0, "!=", 1),), branch)
    verify((rows, signed, rows), ((0, 0, "*", 1), (0, 1, ">", 0)),
           ("+", ("*", col(1, 1), col(2)), col(0, 1)))
    # Child projections recur across 64 distributed terms.
    factors = [("+", col(i % 3, 1), col(i % 3, 2)) for i in range(6)]
    verify((rows,) * 3, ((0, 0, "!=", 0), (0, 0, ">=", 0)), tree("*", factors))
    # A fixed zero vector can eliminate all projected terms.
    verify((rows, signed), ((0, 3, "==", 2),),
           ("*", ("+", col(0, 1), col(0, 2)), col(1, 1)))
    expr = col(0)
    for i in range(31):
        expr = ("-", i, expr)
    verify((rows,), (), expr)


def formula(rng, n, depth, budget, favorites):
    if not depth or rng.randrange(5) == 0:
        if rng.randrange(4) == 0:
            return rng.choice((-1_000_000, -3, -1, 0, 1, 2, 1_000_000))
        if rng.randrange(2):
            return rng.choice(favorites)
        return col(rng.randrange(n), rng.randrange(4))
    op = rng.choice(("+", "-", "*", "*")) if budget > 1 else "*"
    if op == "*":
        a = rng.randint(1, budget)
        b = budget // a
    else:
        a = rng.randrange(1, budget)
        b = budget - a
    return (op, formula(rng, n, depth - 1, a, favorites),
            formula(rng, n, depth - 1, b, favorites))


def randomized():
    rng = Random(510732)
    relations = tuple(RELATIONS) + ("*", "*")
    for case in range(640):
        n = rng.randint(1, 8)
        tables = []
        for i in range(n):
            size = rng.randint(1, 4 if n <= 5 else 2)
            rows = []
            for _ in range(size):
                if rows and rng.randrange(4) == 0:
                    rows.append(rng.choice(rows))
                else:
                    rows.append(tuple(rng.randint(-2, 2) for _ in range(4)))
            tables.append(tuple(rows))
        if case % 23 == 0:
            tables[rng.randrange(n)] = ()
        edges = tuple((rng.randrange(i), rng.randrange(4), rng.choice(relations), rng.randrange(4))
                      for i in range(1, n))
        favorites = (col(rng.randrange(n), rng.randrange(4)), col(rng.randrange(n), rng.randrange(4)))
        expr = formula(rng, n, rng.randint(1, 5), rng.randint(1, 64), favorites)
        verify(tuple(tables), edges, expr)


def planted():
    """Reserve one compatible selection on every tree, including deep chains."""
    rng = Random(10378)
    offset = {"<": 1, ">": -1, "<=": 0, ">=": 0, "!=": 2, "==": 0, "*": 1}
    for case in range(112):
        n = 2 + case % 7
        anchors = [[rng.randint(-4, 4) for _ in range(4)] for _ in range(n)]
        edges = []
        for i in range(1, n):
            p = (0, i - 1, rng.randrange(i))[case % 3]
            op = rng.choice(tuple(offset))
            a, b = rng.randrange(4), rng.randrange(4)
            anchors[i][b] = anchors[p][a] + offset[op]
            edges.append((p, a, op, b))
        tables = tuple((tuple(row), tuple(rng.randint(-4, 4) for _ in range(4)))
                       for row in anchors)
        common = ("*", col(0, 3), col(0, 3))
        varying = ("-", col(1, 1), ("*", col(n - 1, 2), col(n - 1, 2)))
        verify(tables, tuple(edges), ("*", common, varying))
        verify(tables, tuple(edges), 1)


def bound():
    # Exactly 95 nodes. The first field occurs six times per table, so every
    # selection gives the same power despite opposite signs within each table.
    n, m = 16384, 1_000_000
    rows = ((m, 0, 0, 0), (-m, 0, 0, 0)) * (n // 2)
    expr = tree("*", [col(i) for i in range(8)] * 6)
    verify((rows,) * 8, ((0, 0, "*", 0),) * 7, expr, (n ** 8) * (m ** 48))
    # Only the first table chooses a sign freely. Every descendant must agree.
    edges = tuple((i - 1, 0, "==", 0) for i in range(1, 8))
    verify((rows,) * 8, edges, 1, 2 * (n // 2) ** 8)


if __name__ == "__main__":
    comparisons()
    special()
    randomized()
    planted()
    bound()
    print("Passed 640 random trees, 112 planted trees, directed cases and two analytical bounds.")
