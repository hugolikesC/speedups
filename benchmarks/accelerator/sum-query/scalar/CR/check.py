"""Small exhaustive comparisons and closed forms for the scalar solver."""

import sys
from itertools import product
from math import comb
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


RELATIONS = ("==", "!=", "<", "<=", ">", ">=", "*")


def accepts(x, op, y):
    if op == "==":
        return x == y
    if op == "!=":
        return x != y
    if op == "<":
        return x < y
    if op == "<=":
        return x <= y
    if op == ">":
        return x > y
    if op == ">=":
        return x >= y
    assert op == "*"
    return True


def literal(tree, selection):
    if type(tree) is int:
        return tree
    op, a, b = tree
    if op == "col":
        return selection[a][b]
    x = literal(a, selection)
    y = literal(b, selection)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def oracle(tables, edges, tree):
    total = 0
    for chosen in product(*tables):
        for i, (p, a, op, b) in enumerate(edges, 1):
            if not accepts(chosen[p][a], op, chosen[i][b]):
                break
        else:
            total += literal(tree, chosen)
    return total


def check(tables, edges, expr, expected=None):
    if expected is None:
        expected = oracle(tables, edges, expr)
    result = solve(tables, edges, expr)
    assert type(result) is int
    assert result == expected, (result, expected, expr, edges, tuple(map(len, tables)))


def col(i, j):
    return "col", i, j


def times(values):
    if len(values) == 1:
        return values[0]
    half = len(values) // 2
    return "*", times(values[:half]), times(values[half:])


def small_random():
    rng = Random(629104)
    pool = (-4, -2, -1, 0, 0, 1, 2, 4)
    for trial in range(800):
        n = 1 + trial % 8
        tables = []
        for i in range(n):
            size = rng.randint(1, 3)
            table = [tuple(rng.choice(pool) for _ in range(4)) for _ in range(size)]
            if size > 1 and rng.randrange(4) == 0:
                table[-1] = table[0]
            tables.append(tuple(table))
        if trial % 19 == 0:
            tables[rng.randrange(n)] = ()
        edges = tuple(
            (rng.randrange(i), rng.randrange(4), rng.choice(RELATIONS), rng.randrange(4))
            for i in range(1, n)
        )

        def formula(depth):
            if depth == 0 or rng.randrange(5) == 0:
                if rng.randrange(4) == 0:
                    return rng.choice(pool)
                return col(rng.randrange(n), rng.randrange(4))
            left = formula(depth - 1)
            right = left if rng.randrange(7) == 0 else formula(depth - 1)
            return rng.choice(("+", "-", "*")), left, right

        check(tuple(tables), edges, formula(3))


def planted():
    # Pick one consistent row per table before scattering it among alternatives.
    rng = Random(397)
    for trial in range(168):
        n = 3 + trial % 6
        edges = []
        path = []
        tables = []
        for i in range(n):
            row = [rng.randrange(-3, 4) for _ in range(4)]
            if i:
                parent = rng.randrange(i)
                left, right = rng.randrange(4), rng.randrange(4)
                op = RELATIONS[(3 * i + trial) % len(RELATIONS)]
                key = path[parent][left]
                if op == "==":
                    row[right] = key
                elif op == "!=":
                    row[right] = key + rng.choice((-1, 1))
                elif op in (">", ">="):
                    row[right] = key - (1 if op == ">" else rng.randrange(2))
                elif op in ("<", "<="):
                    row[right] = key + (1 if op == "<" else rng.randrange(2))
                edges.append((parent, left, op, right))
            path.append(tuple(row))
            choices = [path[-1], tuple(rng.randrange(-3, 4) for _ in range(4))]
            if (trial + i) % 5 == 0:
                choices.append(path[-1])
            rng.shuffle(choices)
            tables.append(tuple(choices))

        x = col(0, 1)
        y = col(n - 1, 2)
        z = col(n // 2, 0)
        expr = ("+", ("*", ("-", x, y), ("+", y, z)), ("-", ("*", x, z), 3))
        if trial % 4 == 0:
            expr = times([("+", col(i, 0), col(i, 1)) for i in range(min(n, 5))])
        check(tuple(tables), tuple(edges), expr)


def boundaries():
    first = ((1, 4, -2, 3), (1, 4, -2, 3), (3, -1, 0, 5), (-2, 0, 1, -4))
    second = ((8, -2, 3, 2), (-6, 1, 2, -5), (1, 1, 3, 4), (2, 2, 0, 7))
    x, y, z = col(0, 2), col(1, 3), col(1, 0)
    expressions = (1, -7, x, y, ("*", x, y), ("+", ("*", x, y), z),
                   ("-", ("*", y, z), ("*", y, y)), ("-", col(0, 0), col(1, 1)))
    for op in RELATIONS:
        for expr in expressions:
            check((first, second), ((0, 0, op, 1),), expr)
            check((second, first), ((0, 1, op, 0),), expr)
            check((first, second[:1]), ((0, 0, op, 1),), expr)
            check((first[:1], second), ((0, 0, op, 1),), expr)

    # The other sort direction uses the distinct parent thresholds.
    wide = tuple((i % 7 - 3, i % 9 - 4, 7 - i, i) for i in range(23))
    for op in ("<", "<=", ">", ">="):
        for expr in expressions:
            check((first, wide), ((0, 0, op, 1),), expr)
        check((first, wide, second), ((0, 0, op, 1), (1, 2, "!=", 2)),
              ("+", ("*", x, y), col(2, 0)))

    # The two child groups cancel globally but some exclusions are nonzero.
    signed = ((1, 8, 1, 2), (2, -8, 3, 5))
    check((first, signed), ((0, 0, "!=", 0),), col(1, 1), -16)
    check((first, signed), ((0, 0, "!=", 0),), ("+", col(1, 1), col(1, 3)))

    # Filtering one row fixes successive neighbours, including an earlier one.
    chain = ((0, 0, "==", 0), (1, 0, "==", 0), (2, 0, "==", 0))
    check((first, signed, signed, signed[:1]), chain, ("*", col(0, 1), col(3, 1)))
    check((first, signed, signed, signed[1:]), chain, 1)
    check((first, second), ((0, 0, "==", 1),), ("-", ("*", x, y), ("*", y, x)))
    check((first,), (), times([x] * 48))
    check((first[:1], second[:1]), ((0, 0, ">", 1),), ("-", ("*", x, y), -2))
    check((first[:1], second[:1]), ((0, 0, "<", 1),), 67)
    check((first[:1], second[:1]), ((0, 0, "*", 1),), ("+", x, y))

    # Each term needs a different subset of the seven connected tables.
    terms = [("+", col(i, 2), col(i + 1, 3)) for i in range(6)]
    edges = ((0, 0, "<=", 0), (0, 1, "!=", 1), (1, 1, "==", 1),
             (2, 2, ">=", 2), (2, 1, "<", 3), (4, 3, ">", 2))
    check((first[:1] + first[2:3],) * 7, edges, times(terms))
    check((first,) * 6, ((0, 0, "*", 0),) * 5, times(
        [("+", col(i, 1), col(i, 2)) for i in range(6)]
    ))


def large():
    # Each edge is true. The mean of the squared field is one, the last
    # field averages three and independent signed fields have zero mean.
    n = 2048
    repeated = ((0, -1, 3, 1), (0, 1, 3, 5)) * (n // 2)
    edges = ((0, 0, "==", 0),) * 7
    expr = ("+", times([col(0, 1), col(0, 1), col(3, 3)]),
            ("*", col(5, 1), col(7, 1)))
    check((repeated,) * 8, edges, expr, 3 * n**8)

    # Nondecreasing chains with repetitions count multisets of eight.
    keys = tuple((i, 0, 0, 0) for i in range(n))
    chain = tuple((i, 0, "<=", 0) for i in range(7))
    check((keys,) * 8, chain, 1, comb(n + 7, 8))

    # Maximum row count, alternating signs and identical physical copies.
    m = 16384
    tables = tuple(((i, (-1)**i * 1000000, 0, 0),) * m for i in range(8))
    chain = tuple((i, 0, "<", 0) for i in range(7))
    expr = ("-", ("*", col(0, 1), col(7, 1)), col(3, 1))
    check(tables, chain, expr, m**8 * (-10**12 + 10**6))


if __name__ == "__main__":
    boundaries()
    small_random()
    planted()
    large()
