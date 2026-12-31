"""Deterministic Cartesian oracle and analytically checked large cases."""

from itertools import product
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def accepts(left, op, right):
    if op == "==":
        return left == right
    if op == "!=":
        return left != right
    if op == "<":
        return left < right
    if op == ">":
        return left > right
    if op == "<=":
        return left <= right
    if op == ">=":
        return left >= right
    assert op == "*"
    return True


def value(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    x = value(a, rows)
    y = value(b, rows)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    return x * y


def exhaustive(tables, edges, expr):
    total = 0
    for rows in product(*tables):
        for i, (p, a, op, b) in enumerate(edges, 1):
            if not accepts(rows[p][a], op, rows[i][b]):
                break
        else:
            total += value(expr, rows)
    return total


def check(tables, edges, expr, expected=None):
    exact = exhaustive(tables, edges, expr)
    if expected is not None:
        assert exact == expected, (exact, expected)
    result = solve(tables, edges, expr)
    assert type(result) is int and result == exact, (tables, edges, expr, result, exact)
    return exact


def col(i, j=0):
    return ("col", i, j)


def examples():
    left = ((0, -3, 2, 1), (-4, 2, 2, 2), (2, 7, 1, 3), (0, 3, 0, 4))
    right = ((1, 3, -4, 0), (4, 5, 0, 1), (4, 5, 0, 1), (1, 3, 3, 1))
    inverse = {"==": "==", "!=": "!=", "<": ">", "<=": ">=", ">": "<", ">=": "<=", "*": "*"}
    for op, reverse in inverse.items():
        for u, v in ((left, right), (left[:1], right), (left, right[:1]), (left[:1], right[:1])):
            edges = ((0, 0, op, 2),)
            swapped = ((0, 2, reverse, 0),)
            f = ("-", ("*", col(0, 1), col(1, 3)), col(1, 1))
            g = ("-", ("*", col(1, 1), col(0, 3)), col(0, 1))
            check((v, u), swapped, g, check((u, v), edges, f))
            check((u, v), edges, 1)
            check((u, v), edges, ("*", col(0, 2), col(1)))
            check((u, ()), edges, f, 0)

    # The sum of a field can vanish while the same rows still contribute to
    # another term. A moment of zero is not an empty join.
    opposite = ((0, 5, 1, 0), (0, -5, 1, 0))
    check((opposite, opposite), ((0, 0, "==", 0),), ("+", col(1, 1), 4), 16)
    check((opposite, opposite), ((0, 0, "==", 0),), ("*", col(1, 1), col(1, 1)), 100)
    # Both rows at key 1 cancel. There are also missing keys, so a retained
    # sorted prefix can shrink even when its endpoint survives.
    middle = tuple((i, i + 1, -i, 0) for i in range(-3, 4))
    fixed = ((1, -3, 0, 0), (1, 3, 1, 0), (-1, -2, 0, 0), (2, 9, 0, 0))
    varying = ("*", col(2, 1), ("+", col(1, 2), col(3, 1)))
    for op in inverse:
        edges = ((0, 0, op, 0), (1, 0, "==", 0), (1, 1, "!=", 2))
        check((left, middle, fixed, right), edges, varying)
    x, y = col(0, 0), col(0, 1)
    check((left,), (), ("-", ("*", x, y), ("*", y, x)), 0)
    check(((),), (), 1, 0)
    check((left, left, right), ((0, 0, "*", 0), (0, 1, "!=", 0)), -4)

    # Nonconsecutive subtree indices, crossed independent components, signed
    # common weights, ties and separately repeated subtree signatures.
    tree = ((0, 0, "==", 2), (0, 0, "*", 0), (1, 1, ">", 2),
            (0, 2, "<=", 0), (2, 0, "!=", 1))
    f = ("*", ("+", col(0, 1), col(1, 0)), ("-", col(3), col(4, 1)))
    g = ("*", ("+", col(2), col(5, 1)), ("+", col(3, 1), col(1)))
    check((left, right, right, left, right, left), tree, ("-", f, g))
    check((left, right, right, left, right, left), tree, ("*", f, g))
    check((left, right, right, left, right, left), tree, 1)
    # Many children cannot match. Only the few surviving keys matter.
    many = tuple((i - 40, i % 3, i, 8) for i in range(80))
    check((left, many), ((0, 0, "==", 0),), ("+", col(1, 1), x))
    # A large set of duplicates differs only in a dead field.
    repeated = tuple((i % 3, i % 2, 1, i) for i in range(300))
    poly = ("-", ("+", ("*", col(1), col(1, 1)), 4), ("*", col(1), col(1)))
    common = ("*", col(2, 1), col(3, 1))
    for op in inverse:
        check((left, repeated), ((0, 0, op, 0),), ("+", col(1, 1), ("*", col(1), x)))
        check((left, right), ((0, 0, op, 2),), ("*", ("-", x, y), col(1, 1)))
        # The polynomial varies only at the interior table. All other
        # factors are common, including a disconnected component.
        edges = ((0, 0, op, 0), (1, 1, "!=", 0), (1, 1, "*", 0))
        check((left[:2], repeated, left[:2], right[:2]), edges, ("*", common, poly))

    # The product of six binomials has 64 terms before collection.
    factors = [("+", col(i, 1), col((i + 1) % 6, 2)) for i in range(6)]
    expr = factors[0]
    for factor in factors[1:]:
        expr = ("*", expr, factor)
    check((left[:2],) * 6, tuple(((i - 1) // 2, 1, "!=", 0) for i in range(1, 6)), expr)
    # 48 identical factors occupy 95 nodes and fit one exponent byte.
    power = x
    for _ in range(5):
        power = ("*", power, power)
    check((((10**6, 0, 1, 0), (-10**6, 3, 0, 1)),), (), ("*", power, power[1]), 2 * 10**288)
    deep = y
    for _ in range(31):
        deep = ("-", 1, deep)
    check((left,), (), deep)


def random_case(rng, case):
    n = rng.randint(1, 8)
    relations = ("*", "==", "!=", "<", ">", "<=", ">=")
    tables, edges = [], []
    for i in range(n):
        width = 1 if case % 19 == 0 else rng.randint(1 if case % 3 else 2, 3 if n < 6 else 2)
        row = [rng.randrange(-3, 4) for _ in range(4)]
        if i:
            p = rng.randrange(i)
            a, b = rng.randrange(4), rng.randrange(4)
            op = rng.choice(relations)
            edges.append((p, a, op, b))
            # Guarantee one surviving combination in half the tests.
            if case % 2:
                row[b] = tables[p][0][a] + {"<": 1, ">": -1, "!=": -1}.get(op, 0)
        rows = [tuple(row)]
        for _ in range(width - 1):
            if rng.randrange(5) == 0:
                rows.append(rows[0])
            else:
                rows.append(tuple(rng.choice((-10**6, -2, -1, 0, 1, 2, 10**6)) for _ in range(4)))
        if case % 2 == 0:
            rng.shuffle(rows)
        tables.append(tuple(rows))
    if case % 37 == 0:
        tables[rng.randrange(n)] = ()

    def field():
        return col(rng.randrange(n), rng.randrange(4))

    def expression(depth):
        if not depth or rng.randrange(6) == 0:
            return field() if rng.randrange(4) else rng.randint(-5, 5)
        # Two depth-three operands contain at most 16 terms each.
        op = rng.choice(("+", "-") if depth == 4 else ("*", "*", "+", "-"))
        return (op, expression(depth - 1), expression(depth - 1))

    x, y = field(), field()
    forms = (x, rng.randint(-7, 7), ("*", ("*", x, x), y), ("+", ("*", x, y), x),
             ("-", ("*", y, x), ("*", x, y)), expression(3), expression(3), expression(4))
    return tuple(tables), tuple(edges), rng.choice(forms)


def large():
    n = 16384
    rows = ((3, 5, -1, 0), (-2, 7, 1, 0)) * (n // 2)
    edges = tuple((i, 1, "*", 2) for i in range(7))
    # E[X Y] = 1/2 within a row. On independent rows E[X+2] = 5/2 and
    # E[X^2] = 13/2. The exact mean is (5/4 - 4) * 13/2 = -143/8.
    part = ("*", ("*", col(0), col(0, 1)), ("+", col(1), 2))
    formula = ("*", ("-", part, 4), ("*", col(7), col(7)))
    result = solve((rows,) * 8, edges, formula)
    assert type(result) is int and result == -143 * n**8 // 8
    # Every equality below passes, giving a dense connected tree.
    edges = tuple(((i - 1) // 2, 3, "==", 3) for i in range(1, 8))
    assert solve((rows,) * 8, edges, -7) == -7 * n**8
    assert solve((rows,) * 8, edges, formula) == result


if __name__ == "__main__":
    examples()
    rng = Random(2810301)
    for case in range(960):
        check(*random_case(rng, case))
    large()
    print("Passed hand checks, 960 random trees and analytic 16384**8 cases")
