"""Check exact row semantics against a Cartesian oracle on small inputs."""

from itertools import product
from math import prod
import os
from random import Random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from candidate import solve


def qualifies(x, test, y):
    if test == "==":
        return x == y
    if test == "!=":
        return x != y
    if test == "<":
        return x < y
    if test == "<=":
        return x <= y
    if test == ">":
        return x > y
    if test == ">=":
        return x >= y
    assert test == "*"
    return True


def value(node, rows):
    if type(node) is int:
        return node
    op, x, y = node
    if op == "col":
        return rows[x][y]
    a, b = value(x, rows), value(y, rows)
    if op == "-":
        return a - b
    if op == "+":
        return a + b
    assert op == "*"
    return a * b


def oracle(tables, edges, expression):
    total = 0
    for selection in product(*tables):
        for i, (p, a, op, b) in enumerate(edges, 1):
            if not qualifies(selection[p][a], op, selection[i][b]):
                break
        else:
            total += value(expression, selection)
    return total


def shape(node):
    if type(node) is int or node[0] == "col":
        return 1, 1, 1
    op, x, y = node
    m, d, t = shape(x)
    n, e, u = shape(y)
    return m + n + 1, 1 + max(d, e), t * u if op == "*" else t + u


def compare(tables, edges, expression, hand=None):
    assert prod(map(len, tables)) <= 1024
    assert len(tables) == len(edges) + 1
    nodes, depth, terms = shape(expression)
    assert nodes <= 95 and depth <= 32 and terms <= 64
    expected = oracle(tables, edges, expression)
    if hand is not None:
        assert expected == hand
    actual = solve(tables, edges, expression)
    assert type(actual) is int and actual == expected, (tables, edges, expression, actual, expected)
    return actual


def col(i, k):
    return ("col", i, k)


def boundaries():
    # Different cardinalities force both choices of ordered comparison axis.
    reverse = {"==": "==", "!=": "!=", "*": "*", "<": ">", "<=": ">=", ">": "<", ">=": "<="}
    x, y = col(0, 1), col(1, 1)
    for left, right in (
        ((-2, 1), tuple(range(-16, 16))), ((1, 1), tuple(range(-16, 16))),
        ((0,), (-2, 0, 2)), ((-2, -1, 0, 1, 2), (0, 0, 1)),
        ((1, 1), (1, 2, 3)), ((-3, -2, -1, 1), (-5, 5)),
        ((1, 1), (1, 1)), ((-5, -5), (2, 2)), ((0, 1), (-2, -1, 0, 1, 2)),
        ((-3, -2), (1, 2)), ((-1, -1, 1, 1), (-1, 0, 0, 1)),
    ):
        a = tuple((k, 2 * i - 1, -3, 4) for i, k in enumerate(left))
        b = tuple((9, 3 - 2 * i, k, -7) for i, k in enumerate(right))
        for op, flip in reverse.items():
            for expr, swapped in (
                (1, 1), (("*", x, y), ("*", y, x)),
                (("-", x, y), ("-", y, x)),
                (("+", ("*", y, y), ("-", x, y)), ("+", ("*", x, x), ("-", y, x))),
            ):
                answer = compare((a, b), ((0, 0, op, 2),), expr)
                compare((b, a), ((0, 2, flip, 0),), swapped, answer)

    # Per-key contributions can cancel globally without vanishing locally.
    a = ((-1, 2, 9, 4), (1, 5, -1, 1))
    b = ((-1, -3, 0, 0), (1, 3, 0, 0))
    compare((a, b), ((0, 0, "==", 0),), ("*", x, y), 9)
    compare((a, b), ((0, 0, "!=", 0),), ("*", x, y), -9)
    compare((a, b, b), ((0, 0, "==", 0), (0, 0, "==", 0)), ("*", y, col(2, 1)), 18)
    compare((a, b), ((0, 0, "*", 0),), ("-", ("*", x, y), ("*", y, x)), 0)
    compare((a, ()), ((0, 0, "*", 0),), 99, 0)
    compare((a, b, a), ((0, 0, "*", 2), (1, 0, "==", 0)), ("+", x, y), 14)
    compare((a, a, a), ((0, 2, "==", 3), (1, 0, ">=", 0)), ("+", y, 10), 0)
    compare((a,), (), ("*", col(0, 0), col(0, 1)), 3)
    compare((a,), (), x, 7)
    compare((a,), (), -9, -18)

    # Adjacent siblings share a parent key but use different comparisons.
    fields = ("+", ("*", x, y), ("-", col(2, 1), col(3, 1)))
    edges = ((0, 0, "<=", 0), (0, 0, "!=", 0), (0, 1, ">=", 1))
    compare((a, b, a, b), edges, fields)
    # A shared independent scalar coexists with a sibling that cancels out.
    independent = ((0, 0, "*", 0), (0, 0, "*", 0), (2, 0, "==", 0))
    compare((a, b, a, b), independent, ("*", x, ("+", y, col(2, 1))))
    compare((a, b, a, b), independent, ("*", y, ("-", x, col(3, 1))), 0)


def random_trees():
    rng = Random(376441)
    operators = ("==", "<", "<=", ">", ">=", "!=", "*")
    integers = (-1000000, -4, -1, 0, 0, 1, 3, 1000000)
    for k in range(640):
        n = 1 + rng.randrange(8)
        tables = []
        room = 128
        for i in range(n):
            count = rng.randint(1, min(room, 4))
            room //= count
            rows = [tuple(rng.choice(integers) for _ in range(4)) for _ in range(count)]
            if rng.randrange(4) == 0:
                rows[-1] = rows[0]
            tables.append(tuple(rows))

        edges = []
        for i in range(1, n):
            p = rng.randrange(i)
            a, b = rng.randrange(4), rng.randrange(4)
            choices = operators
            if k % 2 == 0:
                # Force at least one path through the predicates.
                choices = [op for op in operators if qualifies(tables[p][0][a], op, tables[i][0][b])]
            edges.append((p, a, rng.choice(choices), b))
        if k % 37 == 0:
            tables[rng.randrange(n)] = ()

        def formula(depth):
            if depth == 0 or rng.randrange(5) == 0:
                if rng.randrange(4) == 0:
                    return rng.choice(integers)
                return col(rng.randrange(n), rng.randrange(4))
            first = formula(depth - 1)
            second = first if rng.randrange(5) == 0 else formula(depth - 1)
            return rng.choice(("+", "-", "*")), first, second

        compare(tuple(tables), tuple(edges), formula(3))


def formula_limits():
    pair = ((-1, 2, -5, 4), (1, -7, 3, 1))
    tables = (pair,) * 8
    edges = ((0, 0, "<=", 0), (0, 0, "!=", 0), (0, 1, ">=", 1),
             (1, 0, "==", 0), (1, 0, "*", 0), (5, 1, "!=", 1), (3, 0, "<=", 0))
    factors = [("-", col(i, 1), col(i + 1, 2)) for i in range(6)]
    factors.extend([col(7, 3)] * 10)
    while len(factors) > 1:
        factors = [("*", a, b) for a, b in zip(factors[::2], factors[1::2])]
    expr = factors[0]
    for _ in range(26):
        expr = ("*", expr, col(7, 3))
    assert shape(expr) == (95, 32, 64)
    compare(tables, edges, expr)
    compare(tables, tuple((0, 0, "<=", 0) for _ in range(7)), expr)
    powers = [col(7, 3)] * 48
    while len(powers) > 1:
        odd = powers[-1:] if len(powers) % 2 else []
        powers = [("*", a, b) for a, b in zip(powers[::2], powers[1::2])] + odd
    compare(tables, edges, powers[0])


def independent_bound():
    n = 16384
    rows = ((-1000000, 5, -2, 9), (1000000, 7, 8, -9)) * (n // 2)
    tables = (rows,) * 8
    edges = ((0, 0, "*", 0),) * 7
    expr = ("+", ("*", col(0, 1), ("*", col(7, 0), col(7, 1))), ("-", col(4, 2), 13))
    # Mean of column 1 is 6. The same-row product has mean 1,000,000.
    # Column 2 has mean 3. All eight choices count in the multiplicity.
    expected = (6 * 1000000 + 3 - 13) * n ** 8
    actual = solve(tables, edges, expr)
    assert type(actual) is int and actual == expected


def mixed_bound():
    # Every parent key is zero. The three strict or equality constraints
    # each accept 16 rows, the next three accept 32, and the last accepts 48.
    root = ((0, 5, 0, 0),) * 48
    child = ((-1, 1, 0, 0), (0, -2, 0, 0), (1, 4, 0, 0)) * 16
    edges = tuple((0, 0, op, 0) for op in ("==", "<", ">", "<=", ">=", "!=", "*"))
    expr = ("+", ("*", col(0, 1), col(1, 1)), ("-", col(2, 1), col(3, 1)))
    expected = (5 * -2 + 4 - 1) * 48 * 16 ** 3 * 32 ** 3 * 48
    actual = solve((root,) + (child,) * 7, edges, expr)
    assert type(actual) is int and actual == expected


if __name__ == "__main__":
    boundaries()
    random_trees()
    formula_limits()
    independent_bound()
    mixed_bound()
