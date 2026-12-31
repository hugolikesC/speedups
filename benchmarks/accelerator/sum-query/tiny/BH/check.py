"""Deterministic differential tests against explicit Cartesian selections."""

from itertools import product
from math import prod
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tiny import solve


def accepted(x, op, y):
    return (op == '*' or op == '==' and x == y or op == '!=' and x != y
            or op == '<' and x < y or op == '<=' and x <= y
            or op == '>' and x > y or op == '>=' and x >= y)


def value(expr, selection):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == 'col':
        return selection[a][b]
    left, right = value(a, selection), value(b, selection)
    if op == '+':
        return left + right
    if op == '-':
        return left - right
    return left * right


def brute(tables, edges, expr):
    total = 0
    for selection in product(*tables):
        for child, (parent, a, op, b) in enumerate(edges, 1):
            if not accepted(selection[parent][a], op, selection[child][b]):
                break
        else:
            total += value(expr, selection)
    return total


def shape(expr):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    op, a, b = expr
    if op == 'col':
        return 1, 1, 1
    n1, d1, t1 = shape(a)
    n2, d2, t2 = shape(b)
    return 1 + n1 + n2, 1 + max(d1, d2), t1 * t2 if op == '*' else t1 + t2


def verify(tables, edges, expr, known=None):
    assert 1 <= len(tables) <= 8 and len(edges) + 1 == len(tables)
    assert max(map(len, tables)) <= 128 and prod(map(len, tables)) <= 4096
    nodes, depth, terms = shape(expr)
    assert nodes <= 95 and depth <= 32 and terms <= 64
    expected = brute(tables, edges, expr)
    if known is not None:
        assert expected == known
    actual = solve(tables, edges, expr)
    assert type(actual) is int and actual == expected, (expr, edges, actual, expected)


def random_checks(ops):
    rng = Random(130941)
    fields = (-1_000_000, -4, -2, -1, 0, 0, 1, 2, 4, 1_000_000)
    seen = set()

    def row():
        return tuple(rng.choice(fields) for _ in range(4))

    for trial in range(560):
        width = rng.randint(1, 8)
        room = 256
        tables = []
        for i in range(width):
            count = rng.randint(1, min(4, room))
            room //= count
            rows = [row() for _ in range(count)]
            if count > 1 and rng.randrange(4) == 0:
                rows[-1] = rows[0]
            tables.append(tuple(rows))
        if trial % 19 == 0:
            tables[rng.randrange(width)] = ()
        tables = tuple(tables)
        edges = tuple(
            (rng.randrange(i), rng.randrange(4), rng.choice(ops), rng.randrange(4))
            for i in range(1, width)
        )
        seen.update(edge[2] for edge in edges)

        def column():
            return 'col', rng.randrange(width), rng.randrange(4)

        def nested(depth):
            if not depth or rng.randrange(4) == 0:
                return column() if rng.randrange(3) else rng.choice(fields)
            a = nested(depth - 1)
            b = nested(depth - 1) if rng.randrange(4) else a
            return rng.choice(('+', '-', '*')), a, b

        x, y = column(), column()
        k = rng.choice(fields)
        arithmetic = rng.choice(('+', '-', '*'))
        formulas = (k, x, (arithmetic, x, y), (arithmetic, x, x),
                    (arithmetic, k, x), (arithmetic, x, k), (arithmetic, k, k),
                    ('-', ('*', x, y), ('*', y, x)), nested(4), nested(3))
        expr = formulas[trial % len(formulas)]
        if shape(expr)[2] > 64:
            expr = nested(3)
        verify(tables, edges, expr)
    assert seen == set(ops)


def boundaries(ops):
    x, y, z = ('col', 0, 1), ('col', 1, 2), ('col', 2, 3)
    left = ((-2, 2, 3, 0), (0, -2, 1, 0), (0, -2, 1, 0), (3, 1, 0, -3))
    right = ((0, 4, -2, 0), (3, 5, 0, 7), (-2, 2, 1, 1), (0, 7, 2, -3))
    for op in ops:
        edge = ((0, 0, op, 0),)
        for expr in (0, -7, x, y, ('+', x, y), ('-', y, x), ('*', x, y),
                     ('*', y, y), ('-', 4, y), ('*', ('+', x, 1), ('-', y, 3))):
            verify((left, right), edge, expr)
        verify((left * 32, right * 8), edge, ('*', x, y))
        verify((left, right, left), edge + ((0, 2, op, 1),), ('+', x, z))
        verify((left, right, left), edge + ((1, 2, op, 1),), ('*', z, x))
        verify((left, right, left), edge + ((1, 2, op, 1),), ('*', ('+', z, y), x))
        verify((left, ()), edge, 4, 0)
        verify(((), right), edge, ('*', x, y), 0)

    # Weighted sibling branches combine at the same physical root row.
    w = ('col', 3, 3)
    fixed = ('*', ('+', 5, 8), ('-', -3, 4))
    local_y = ('-', ('*', y, ('col', 1, 1)), y)
    local_z = ('+', ('*', z, z), 1)
    for op1, op2 in product(ops, repeat=2):
        branch = ((0, 0, op1, 0), (0, 0, op2, 0), (1, 0, '!=', 0))
        data = (left, right, right, left[:2])
        verify(data, branch, ('*', local_y, local_z))
        verify(data, branch, ('-', w, local_z))
        verify(data, branch, ('+', fixed, local_y))
        verify(data, branch, ('*', fixed, local_y))
        verify(data, branch, ('*', ('-', x, w), ('+', y, z)))
        verify(data, branch, fixed)
        only = (left[:1], right[:1], right[:1], left[:1])
        verify(only, branch, ('-', w, ('*', x, z)))

    # The mean of this column vanishes but its second moment does not.
    signed = ((0, -3, 0, 0), (0, 3, 0, 0))
    verify((signed, right), ((0, 0, '*', 0),), ('*', x, x), 72)
    verify((signed, right), ((0, 0, '>', 1),), 15, 0)
    verify((signed, right, left), ((0, 0, '*', 0), (0, 0, '*', 0)), ('-', 1, x), 32)
    verify(((),), (), ('*', ('-', x, 1), x), 0)
    verify((left,), (), ('*', ('+', 2, 3), ('-', 4, 9)), -100)

    deep = x
    for _ in range(31):
        deep = ('-', -9, deep)
    verify((left,), (), deep)
    leaves = [x, 1, y, -2] * 12
    while len(leaves) > 1:
        leaves = [('+', leaves[i], leaves[i + 1]) if i + 1 < len(leaves) else leaves[i]
                  for i in range(0, len(leaves), 2)]
    verify((left, right), ((0, 0, '<=', 0),), leaves[0])
    power = ('-', x, y)
    for _ in range(5):
        power = ('*', power, ('-', x, y))
    verify((left, right, signed), ((0, 0, '!=', 0), (0, 1, '*', 0)), power)
    free = tuple((i, 0, '*', 0) for i in range(7))
    verify((left,) * 4 + (signed,) * 4, free, ('-', x, z))
    verify((left,) * 4 + (signed,) * 4, free, ('*', ('-', x, z), ('+', x, y)))
    verify((left[:1],) * 8, free, ('*', ('col', 7, 1), x), 4)


if __name__ == "__main__":
    comparisons = ('*', '==', '!=', '<', '<=', '>', '>=')
    random_checks(comparisons)
    boundaries(comparisons)
    print("Passed 560 random trees, 49 branching comparison pairs and boundary checks")
