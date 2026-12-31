"""Independent enumeration on tiny trees and closed forms on dense ones."""

import operator
import sys
from itertools import product
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


REL = {"==": operator.eq, "!=": operator.ne, "<": operator.lt, ">": operator.gt,
       "<=": operator.le, ">=": operator.ge, "*": lambda x, y: True}
REVERSE = {"<": ">", ">": "<", "<=": ">=", ">=": "<=", "==": "==", "!=": "!=", "*": "*"}
ARITH = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def col(i, j):
    return "col", i, j


def apply_expr(expr, rows):
    if type(expr) is int:
        return expr
    op, x, y = expr
    if op == "col":
        return rows[x][y]
    return ARITH[op](apply_expr(x, rows), apply_expr(y, rows))


def direct(tables, edges, expr):
    assert prod(max(len(t), 1) for t in tables) <= 4096
    total = 0
    for selected in product(*tables):
        for i, (p, a, op, b) in enumerate(edges, 1):
            if not REL[op](selected[p][a], selected[i][b]):
                break
        else:
            total += apply_expr(expr, selected)
    return total


def limits(expr):
    if type(expr) is int or expr[0] == "col":
        return 1, 1, 1
    left, a, x = limits(expr[1])
    right, b, y = limits(expr[2])
    return 1 + left + right, 1 + max(a, b), x * y if expr[0] == "*" else x + y


def check(tables, edges, expr, expected=None):
    nodes, depth, terms = limits(expr)
    assert nodes <= 95 and depth <= 32 and terms <= 64
    if expected is None:
        expected = direct(tables, edges, expr)
    got = solve(tables, edges, expr)
    assert type(got) is int and got == expected, (edges, expr, got, expected)
    return got


def orientation():
    # Move the edge root to its other endpoint, including both rank choices.
    a = ((91, 0, 3, 2), (32, 0, -2, 7), (32, 0, -2, 7), (0, 0, 4, 5))
    b = ((-2, 0, 0, 5), (3, 0, 0, 9), (7, 0, 0, -1),
         (3, 0, 0, -2), (6, 0, 0, 7), (-9, 0, 0, 1))
    for x, y in ((a, b), (a[:1], b), (a, b[:1]), (a[:1], b[:1]), (a, b[-2:])):
        for op in REL:
            left = ("-", ("*", col(0, 3), col(1, 3)), col(0, 0))
            right = ("-", ("*", col(1, 3), col(0, 3)), col(1, 0))
            forward = check((x, y), ((0, 2, op, 0),), left)
            backward = check((y, x), ((0, 0, REVERSE[op], 2),), right)
            assert forward == backward
            check((x, y), ((0, 2, op, 0),), -3)


def branches():
    # A small slot domain under many parent rows encourages blending.
    rows = tuple((i % 3, i - 8, 3 - i % 4, i % 2) for i in range(18))
    child = ((0, -2, 5, 0), (1, 4, 8, 1), (1, -1, 4, 1), (2, 3, 2, 0))
    other = ((0, 5, -1, 3), (1, 3, 4, -3), (0, 5, -1, 3))
    leaf = ((0, -7, 8, 5), (1, 10, 1, -2), (1, -10, 2, 7))
    shared = ("+", col(0, 1), col(2, 2))
    branch = ("-", ("+", col(1, 2), 2), ("*", col(1, 1), col(3, 1)))
    expr = ("+", ("*", shared, branch), ("-", col(1, 1), col(0, 3)))
    for op, second in product(REL, REL):
        edges = ((0, 0, op, 0), (0, 3, second, 0), (1, 3, "==", 0))
        check((rows, child, other, leaf), edges, expr)
    # The child's two signed contributions cancel separately at every key.
    zeros = ((0, 1, 2, -1), (1, -3, 2, 3), (2, 5, 3, -5))
    for op in REL:
        check((rows, zeros), ((0, 0, op, 0),), ("+", col(1, 1), col(1, 3)), 0)
    # Combine signed coefficients on a narrow branch with an attached child.
    factors = (("+", col(0, 1), col(1, 1)), ("-", col(1, 2), col(2, 0)),
               ("+", col(0, 3), col(1, 3)), ("+", col(0, 0), col(1, 0)),
               ("-", col(1, 3), col(2, 2)), ("+", col(1, 2), col(0, 2)))
    dense = 1
    for part in factors:
        dense = ("*", dense, part)
    assert limits(dense)[2] == 64
    for op in REL:
        check((rows, child, leaf), ((0, 0, op, 0), (1, 3, "==", 0)), dense)


def sparse():
    # Missing slots on either side, with fewer, exactly half or more than
    # half of the probe keys absent. Later filters must preserve alignment.
    keys = ((2, 1, -3, 6), (0, 2, 9, 8))
    keep = ((1, 0, 1, 0), (0, -1, 0, 9))
    for missing in range(9):
        rows = tuple(((i % 2) * 2 if i >= missing else -i - 1, i % 3, 3 - i, i)
                     for i in range(8))
        formula = ("-", ("*", col(1, 2), col(2, 3)), col(0, 2))
        for op in ("==", "!="):
            check((rows, keys, keep), ((0, 0, op, 0), (0, 1, "<=", 0)), formula)
            check((keys, rows, keep), ((0, 0, op, 0), (1, 1, "<=", 0)), formula)


def random_query(seed):
    rng = Random(seed)
    n = rng.randint(1, 6)
    edges = []
    tables = []
    for child in range(n):
        table = [[rng.randint(-3, 3) for _ in range(4)] for _ in range(rng.randint(1, 3))]
        if child:
            p = rng.randrange(child)
            a, b = rng.randrange(4), rng.randrange(4)
            op = rng.choice(tuple(REL))
            edges.append((p, a, op, b))
            if seed % 2 == 0 and op != "*":
                table[0][b] = tables[p][0][a] + {"<": 1, ">": -1, "!=": -1}.get(op, 0)
        if len(table) > 1 and rng.randrange(4) == 0:
            table[-1] = table[0][:]
        tables.append(tuple(map(tuple, table)))
    if seed % 29 == 0:
        tables[rng.randrange(n)] = ()

    common = col(rng.randrange(n), rng.randrange(4))

    def formula(depth):
        if not depth or rng.randrange(6) == 0:
            return rng.choice((common, col(rng.randrange(n), rng.randrange(4)),
                               rng.choice((-1_000_000, -1, 0, 2, 1_000_000))))
        x = formula(depth - 1)
        y = formula(depth - 1) if rng.randrange(5) else x
        op = rng.choice(("+", "-", "*", "*"))
        term = (op, x, y)
        return x if limits(term)[2] > 64 else term

    expr = formula(5)
    if seed % 11 == 0:
        expr = ("*", ("-", common, 1), ("+", common, 1))
    if seed % 17 == 0:
        expr = ("-", ("*", common, -5), ("*", -5, common))
    if seed % 19 == 0:
        expr = -7
    return tuple(tables), tuple(edges), expr


def bounds():
    tiny = tuple(((0, -2, i, -1), (1, 3, i + 1, 1)) for i in range(8))
    expr = 1
    for i in range(6):
        expr = ("*", expr, ("+", col(i, 1), col(i + 2, 2)))
    assert limits(expr)[2] == 64
    check(tiny, tuple(((i - 1) // 2, 0, "<=", 0) for i in range(1, 8)), expr)

    # Root key zero admits both keys. Key one requires every child to be one.
    rows = ((0, 6, -4, -1), (1, -2, 2, 1)) * 256
    tables = (rows,) * 8
    open_count = 256 * 512**7
    closed_count = 256**8
    edges = ((0, 0, "<=", 0),) * 7
    expr = ("*", ("+", col(0, 1), col(1, 1)), ("-", col(2, 2), col(3, 3)))
    check(tables, edges, expr, -8 * open_count - 4 * closed_count)
    check(tables, edges, 1, open_count + closed_count)
    assert open_count > 2**64
    independent = ((0, 0, "*", 0),) * 7
    check(tables, independent, col(0, 3), 0)
    power = col(7, 3)
    power = ("*", ("*", power, power), power)
    for _ in range(4):
        power = ("*", power, power)
    assert limits(power)[0] == 95
    extreme = ((-1_000_000, 0, 1, 1_000_000), (1, 1, 0, -1_000_000))
    check((extreme,) * 8, independent, power, 2**8 * 1_000_000**48)


if __name__ == "__main__":
    orientation()
    branches()
    sparse()
    for i in range(768):
        check(*random_query(i))
    bounds()
    print("Passed 768 seeded trees, edge reversals, branch combinations and closed forms.")
