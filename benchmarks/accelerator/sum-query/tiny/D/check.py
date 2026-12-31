"""Independent Cartesian checks for small, valid input trees."""

import sys
from itertools import product
from math import prod
from operator import add, eq, ge, gt, le, lt, mul, ne, sub
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tiny import solve

TEST = {"==": eq, "<": lt, "<=": le, ">": gt, ">=": ge, "!=": ne}
MATH = {"+": add, "-": sub, "*": mul}


def value(expr, choice):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return choice[a][b]
    return MATH[op](value(a, choice), value(b, choice))


def check(tables, edges, expr, hand=None):
    assert 1 <= len(tables) <= 8 and len(edges) == len(tables) - 1
    assert all(len(t) <= 128 for t in tables) and prod(map(len, tables)) <= 4096
    reference = 0
    for choice in product(*tables):
        if all(op == "*" or TEST[op](choice[p][a], choice[c][b])
               for c, (p, a, op, b) in enumerate(edges, 1)):
            reference += value(expr, choice)
    if hand is not None:
        assert reference == hand, (hand, reference)
    result = solve(tables, edges, expr)
    assert type(result) is int and result == reference, (tables, edges, expr, result, reference)


def examples():
    root = ((9, 0, -2, 0),)
    rows = ((-5, 1, 3, 0), (0, 3, 4, 0), (7, 4, 8, 0), (0, -6, 1, 0))
    expected = {"==": -3, "<": 4, "<=": 1, ">": 1, ">=": -2, "!=": 5, "*": 2}
    for op, answer in expected.items():
        edge = ((0, 1, op, 0),)
        check((root, rows), edge, ("col", 1, 1), answer)
        check((root, rows[:1]), edge, -9)
        check((root, rows), edge, ("col", 0, 2))
        check((root, ()), edge, 1, 0)

    x, y = ("col", 0, 0), ("col", 0, 1)
    check((rows,), (), ("*", x, x), 74)
    check((rows, rows, root), ((0, 3, "*", 1), (1, 0, "*", 0)), x, 8)
    plus = ("+", x, y)
    cube = ("*", plus, ("*", plus, plus))
    check((rows,), (), ("*", cube, cube), sum((r[0] + r[1])**6 for r in rows))
    check((rows,), (), ("-", ("*", x, y), ("*", y, x)), 0)
    check((rows, rows, rows), ((0, 1, "*", 0), (0, 3, "*", 2)), -7, -448)
    # The intermediate row is a singleton used in two different comparisons.
    chain = ((0, 0, "<", 1), (1, 1, "<=", 0), (2, 0, "!=", 1))
    check((rows, root, rows, rows), chain, ("+", x, ("col", 3, 1)))
    # The second table is used only by a descendant's predicate.
    check((root, rows, rows), ((0, 0, "*", 0), (1, 0, "==", 0)), 2, 12)
    check((root, rows, rows), ((0, 0, "*", 0), (1, 0, "==", 0)), ("col", 1, 1))
    check((rows, root, root), ((0, 0, ">", 0), (0, 2, "*", 3)), 1, 0)

    # Distinct physical copies count separately, even across all eight tables.
    copies = ((0, 1, -3, 0),) * 2
    tree = ((0, 0, "==", 0), (0, 0, "<", 1), (2, 1, "<=", 1),
            (3, 1, ">", 2), (2, 2, ">=", 2), (5, 0, "!=", 1), (1, 1, "*", 2))
    pair = ("+", ("col", 2, 2), ("col", 5, 1))
    check((copies,) * 8, tree, ("*", pair, ("col", 7, 2)), 6 * 256)

    big = ((10**6, -10**6, 1, 1),) * 128
    check((big, big[:32]), ((0, 1, "<", 0),), ("*", ("*", x, y), ("col", 1, 0)),
          -4096 * 10**18)
    power = x
    for _ in range(5):
        power = ("*", power, power)
    check((big[:2],), (), ("*", power, power[1]), 2 * 10**288)
    deep = y
    for _ in range(31):
        deep = ("-", 1, deep)
    check((rows,), (), deep, 2)


def random_tree(seed):
    rng = Random(seed)
    size = rng.randint(1, 8)
    tables, edges = [], []
    operators = (*TEST, "*")
    for i in range(size):
        length = 1 if seed % 11 == 0 else rng.randint(1, 3 if size < 7 else 2)
        first = [rng.randint(-4, 4) for _ in range(4)]
        if i:
            p, a, b = rng.randrange(i), rng.randrange(4), rng.randrange(4)
            op = rng.choice(operators)
            edges.append((p, a, op, b))
            if seed % 2:
                first[b] = tables[p][0][a] + {"<": 1, ">": -1, "!=": 1}.get(op, 0)
        rows = [tuple(first)]
        for _ in range(length - 1):
            if rng.randrange(4) == 0:
                rows.append(rows[0])
            else:
                rows.append(tuple(rng.choice((-10**6, -1, 0, 1, 10**6)) for _ in range(4)))
        tables.append(tuple(rows))
    if seed % 29 == 0:
        tables[rng.randrange(size)] = ()

    def column():
        return "col", rng.randrange(size), rng.randrange(4)

    def formula(depth):
        if not depth or rng.randrange(6) == 0:
            return column() if rng.randrange(3) else rng.randint(-5, 5)
        return rng.choice(("+", "-", "*")), formula(depth - 1), formula(depth - 1)

    x, y = column(), column()
    expr = rng.choice((x, rng.randint(-3, 3), ("*", x, x), ("-", x, y),
                       ("-", ("+", x, y), ("+", y, x)), formula(3), formula(3)))
    return tuple(tables), tuple(edges), expr


if __name__ == "__main__":
    examples()
    for seed in range(720):
        check(*random_tree(seed))
    print("Passed 720 random trees and hand checks")
