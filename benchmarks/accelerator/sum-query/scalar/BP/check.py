"""Small differential checks plus analytically known large sums."""

from itertools import product
from operator import eq, ne, lt, le, gt, ge
from os.path import abspath, dirname
from random import Random
import sys

sys.path.insert(0, dirname(abspath(__file__)))
from candidate import solve


COMPARE = {"==": eq, "!=": ne, "<": lt, "<=": le, ">": gt, ">=": ge}
FLIP = {"==": "==", "!=": "!=", "<": ">", "<=": ">=", ">": "<", ">=": "<=", "*": "*"}


def evaluate(expr, choice):
    if type(expr) is int:
        return expr
    op, x, y = expr
    if op == "col":
        return choice[x][y]
    a = evaluate(x, choice)
    b = evaluate(y, choice)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    assert op == "*"
    return a * b


def brute(tables, edges, expr):
    total = 0
    for choice in product(*tables):
        for i, (p, a, op, b) in enumerate(edges, 1):
            if op != "*" and not COMPARE[op](choice[p][a], choice[i][b]):
                break
        else:
            total += evaluate(expr, choice)
    return total


def shape(expr):
    if type(expr) is int or expr[0] == "col":
        return 1, 1, 1
    op, x, y = expr
    n, d, w = shape(x)
    m, e, v = shape(y)
    return n + m + 1, max(d, e) + 1, w * v if op == "*" else w + v


def verify(tables, edges, expr, expected=None):
    nodes, depth, width = shape(expr)
    assert nodes <= 95 and depth <= 32 and width <= 64
    if expected is None:
        expected = brute(tables, edges, expr)
    actual = solve(tables, edges, expr)
    assert type(actual) is int and actual == expected, (tables, edges, expr, actual, expected)
    return actual


def col(i, j):
    return ("col", i, j)


def combine(op, terms):
    if len(terms) == 1:
        return terms[0]
    mid = len(terms) // 2
    return op, combine(op, terms[:mid]), combine(op, terms[mid:])


def transpose(expr):
    if type(expr) is int:
        return expr
    op, x, y = expr
    if op == "col":
        return col(1 - x, y)
    return op, transpose(x), transpose(y)


def comparisons():
    x, y, z = col(0, 1), col(1, 2), col(1, 3)
    formulas = (
        -7, x, y, ("*", x, y), ("+", x, -8), ("-", y, 4),
        ("+", ("*", x, y), ("*", x, z)),
        ("-", ("*", x, ("+", y, 1)), ("*", y, x)),
        ("*", ("-", x, y), ("+", x, z)),
        ("+", ("*", y, y), ("*", y, z)),
    )
    # Child weights sum to zero across keys. Buckets need not sum to zero.
    children = ((5, 2, 8, 1), (3, -1, -4, 3), (3, -1, -4, 3), (2, 1, 0, 0))
    for probes in ((2, -1, 0, 1, 2), (-2,), (0,), (3,), (1, 1, 1)):
        parents = tuple((k, 1 - i, i, 2) for i, k in enumerate(probes))
        for rows in (children, children[1:3]):
            for op, reverse in FLIP.items():
                for expr in formulas:
                    value = verify((parents, rows), ((0, 0, op, 1),), expr)
                    swapped = verify((rows, parents), ((0, 1, reverse, 0),), transpose(expr))
                    assert swapped == value


def random_cases():
    rng = Random(280162)
    operators = tuple(FLIP)

    def table():
        rows = []
        for _ in range(rng.randint(1, 3)):
            if rows and rng.randrange(5) == 0:
                rows.append(rng.choice(rows))
            else:
                rows.append(tuple(rng.randint(-2, 2) for _ in range(4)))
        return tuple(rows)

    def formula(n, depth):
        if not depth or rng.randrange(6) == 0:
            if rng.randrange(5) == 0:
                return rng.choice((0, 1, -2, 1_000_000, -1_000_000))
            return col(rng.randrange(n), rng.randrange(4))
        return rng.choice(("+", "-", "*")), formula(n, depth - 1), formula(n, depth - 1)

    for trial in range(680):
        n = rng.randint(1, 8)
        tables = tuple(table() for _ in range(n))
        if trial % 19 == 0:
            j = rng.randrange(n)
            tables = tables[:j] + ((),) + tables[j + 1:]
        edges = []
        for i in range(1, n):
            p = rng.choice((0, i - 1, rng.randrange(i)))
            edges.append((p, rng.randrange(4), rng.choice(operators), rng.randrange(4)))
        expr = formula(n, 3)
        if trial % 5 == 0:
            field = col(rng.randrange(n), rng.randrange(4))
            expr = ("+", ("*", field, field), ("*", field, expr))
        verify(tables, tuple(edges), expr)


def shifted_roots():
    # Fields vary only in the deepest branch. The path passes a sibling
    # and the common factor still needs the original root and that sibling.
    rows = ((0, 3, -2, 4), (1, 2, -4, 1), (1, 2, 1, -3))
    tables = (rows,) * 6
    x, y = col(5, 2), col(5, 3)
    shared = ("*", col(0, 1), col(2, 3))
    expr = ("*", shared, ("+", ("*", x, y), ("-", y, 3)))
    for op in COMPARE:
        edges = ((0, 0, op, 0), (1, 2, "<=", 2), (1, 3, ">=", 3),
                 (3, 1, "!=", 1), (4, 0, "==", 0))
        verify(tables, edges, x)
        verify(tables, edges, expr)
        verify(tables, edges, ("+", expr, ("*", shared, col(4, 0))))
        # A second component can retain the same formula after splitting.
        split = (edges[0], (1, 0, "*", 1)) + edges[2:]
        verify(tables, split, expr)


def boundaries():
    base = ((-2, 5, -3, 1), (1, -1, -3, -2), (1, -1, -3, -2))
    terms = [("-", col(i, 0), col(i, 1)) for i in range(6)]
    wide = combine("*", terms)
    assert shape(wide)[2] == 64
    for edges in (
        ((0, 0, "==", 0), (0, 2, "<", 1), (1, 0, ">=", 3),
         (0, 3, "*", 0), (4, 0, "!=", 1)),
        tuple((i - 1, 0, "<=", 0) for i in range(1, 6)),
        tuple((0, 0, "!=", 1) for _ in range(5)),
        ((0, 0, "*", 0),) * 5,
    ):
        verify((base,) * 6, edges, wide)
    same = combine("*", [col(0, 3)] * 48)
    assert shape(same)[0] == 95
    verify((base,), (), same)
    deep = col(0, 0)
    for i in range(31):
        deep = ("-", deep, col(0, i % 4))
    assert shape(deep)[1] == 32
    verify((base,), (), deep)
    x, y = col(0, 1), col(1, 2)
    verify((base, base), ((0, 0, "==", 0),), ("-", ("*", x, y), ("*", y, x)), 0)
    verify((base, base), ((0, 0, "*", 0),), ("*", 0, ("+", x, y)), 0)

    # Eight independent tables at the row bound represent 2**112 choices.
    n = 16_384
    rows = ((-1_000_000, 2, 5, 9),) * n
    tables = (rows,) * 8
    edges = ((0, 2, "*", 1),) * 7
    power = combine("*", [col(i, 0) for i in range(8) for _ in range(6)])
    verify(tables, edges, power, n**8 * 1_000_000**48)
    verify(tables, edges, ("-", ("*", col(7, 1), col(1, 2)), 11), -(n**8))


if __name__ == "__main__":
    comparisons()
    random_cases()
    shifted_roots()
    boundaries()
    print("Passed 680 random cases, both orientations of every relation and analytical bounds.")
