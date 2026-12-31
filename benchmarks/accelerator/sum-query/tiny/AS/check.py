"""Independent tuple enumeration and small adversarial checks."""

import sys
from itertools import product
from math import prod
from operator import eq, ge, gt, le, lt, ne
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tiny import solve


def evaluate(tree, selection):
    if type(tree) is int:
        return tree
    op, a, b = tree
    if op == "col":
        return selection[a][b]
    left = evaluate(a, selection)
    right = evaluate(b, selection)
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    assert op == "*"
    return left * right


def exhaustive(tables, edges, expr):
    compare = {"==": eq, "!=": ne, ">": gt, ">=": ge, "<": lt, "<=": le}
    result = 0
    for chosen in product(*tables):
        for i, (parent, a, op, b) in enumerate(edges, 1):
            if op != "*" and not compare[op](chosen[parent][a], chosen[i][b]):
                break
        else:
            result += evaluate(expr, chosen)
    return result


def verify(tables, edges, expr, known=None):
    assert max(map(len, tables)) <= 128 and prod(map(len, tables)) <= 4096
    expected = exhaustive(tables, edges, expr)
    if known is not None:
        assert expected == known, (expected, known)
    result = solve(tables, edges, expr)
    assert type(result) is int and result == expected, (tables, edges, expr, result, expected)


def col(i, k):
    return ("col", i, k)


def times(items):
    if len(items) == 1:
        return items[0]
    m = len(items) // 2
    return ("*", times(items[:m]), times(items[m:]))


def special_cases(operators):
    parent = ((3, -1, 1, 0), (5, 0, 4, 0), (-1, 0, 0, 3), (-2, 1, 1, 0))
    child = ((0, 1, -1, 1), (1, 2, -1, 1), (2, 3, 0, 1), (3, 4, 1, 2))
    leaf = ((7, 2, 1, 0), (1, 2, 3, 1), (1, 2, 3, 1), (7, -9, 0, 3))
    for first, second in product(operators, repeat=2):
        edges = ((0, 1, first, 2), (1, 0, second, 3))
        for expr in (-5, ("*", col(0, 0), col(0, 0)), ("-", col(0, 2), col(1, 3)),
                     ("*", col(1, 1), col(1, 1)), col(2, 3)):
            verify((parent, child, leaf), edges, expr)
        verify((parent, child), edges[:1], ("-", col(0, 3), col(1, 2)))

    # Both unobserved children have matches, but never for the same row.
    table = ((1, 3, 2, 4), (2, 0, -1, 7))
    edges = ((0, 0, "*", 0), (1, 0, "==", 0), (1, 0, "==", 0))
    verify((parent, table, table[:1], table[1:]), edges, col(0, 0), 0)
    # Three independent active tables receive nonconstant descendant weights.
    tables = (parent, child, leaf, child, parent[:2], leaf, table)
    edges = ((0, 1, "*", 0), (0, 1, "*", 0), (0, 1, ">=", 2),
             (1, 0, "!=", 2), (2, 0, ">", 3), (3, 1, ">=", 0))
    x, y, z = col(0, 0), col(1, 1), col(2, 3)
    verify(tables, edges, times([x, y, z]))
    verify(tables, edges, ("-", ("*", x, y), ("*", y, z)))
    verify(tables, edges, ("*", ("+", x, y), ("-", y, z)))
    verify(tables, edges, ("+", x, ("*", y, z)))
    # Multiplicities must survive even a one-row intermediate table.
    edges = ((0, 1, "<=", 2), (1, 3, ">", 0), (0, 0, "!=", 2), (2, 1, "==", 1))
    verify((parent, table[:1], leaf, child, child), edges, col(2, 2))
    # Alignment with a predicate-only ancestor and a disconnected component.
    edges = ((0, 1, "==", 2), (1, 0, "*", 0), (1, 0, "<", 3))
    verify((parent, child, table, leaf), edges, ("-", col(1, 1), col(2, 2)))

    # Identical suffix rows multiply the first value seven times, the
    # second twice. The last table is an independent four-way choice.
    roots = ((1, 5, 0, 0), (2, -3, 0, 0))
    links = ((1, 7, 0, 0), (1, 7, 0, 0), (1, 8, 0, 0), (2, 9, 0, 0))
    choices = ((7, 0, 0, 0),) * 3 + ((8, 0, 0, 0),) + ((9, 0, 0, 0),) * 2
    edges = ((0, 0, "==", 0), (1, 1, "==", 0), (0, 1, "*", 0))
    verify((roots, links, choices, leaf), edges, col(0, 1), 116)
    verify((roots, links, choices, leaf), edges, -1, -36)

    # The two factors share rows, so their separate sums cannot be multiplied.
    tables = (parent, child, leaf, parent, table, table, table, table)
    edges = tuple((i, 0, "*", 0) for i in range(7))
    expr = ("*", times([col(i, 0) for i in range(8)]), ("+", col(0, 1), col(7, 2)))
    verify(tables, edges, expr)
    edges = tuple((i, 1, "!=", 2) for i in range(7))
    verify(tables, edges, expr)

    repeated = ((-1_000_000, 2, -3, 4),) * 3
    deep = times([col(0, 0)] * 22)
    for _ in range(26):
        deep = ("*", deep, col(0, 0))
    verify((repeated,), (), deep, 3 * 10**288)
    verify((repeated[:1], table[:1]), ((0, 1, ">", 0),), deep, 10**288)
    verify((repeated[:1], table[:1]), ((0, 1, "<", 0),), deep, 0)
    verify((table, (), table), ((0, 0, "*", 0), (1, 0, "*", 0)), -1, 0)
    roots = tuple((i, 1, -1, i - 64) for i in range(128))
    tail = ((63, 0, 0, 0),) * 32
    verify((roots, tail), ((0, 0, "<=", 0),), col(0, 3), -32 * sum(range(1, 65)))
    verify((roots, tail), ((0, 0, "*", 0),), ("+", col(0, 0), col(1, 0)))
    verify((roots, tail), ((0, 0, ">=", 0),), ("-", col(1, 0), col(0, 3)))


def random_expression(rng, n, trial):
    width = rng.randrange(1, n + 1)
    x = col(0, rng.randrange(4))
    y = col(width - 1, rng.randrange(4))

    def branch(depth):
        if not depth or rng.randrange(5) == 0:
            if rng.randrange(3) == 0:
                return rng.choice((-1_000_000, -1, 0, 1, 1_000_000))
            return col(rng.randrange(width), rng.randrange(4))
        return (rng.choice(("+", "-", "*", "*")), branch(depth - 1), branch(depth - 1))

    mode = trial % 12
    if mode == 0:
        return rng.choice((-11, 0, 1, 3))
    if mode == 1:
        return x
    if mode == 2:
        return ("-", ("*", x, y), ("*", y, x))
    if mode == 3:
        return ("*", ("-", x, y), ("-", x, y))
    if mode == 4:
        return times([("+", col(i % width, 0), col(i % width, 1)) for i in range(6)])
    if mode == 5:
        return ("-", -5, col(n - 1, 2))
    if mode == 6:
        return ("+", times([x, x, x]), ("*", x, col(0, 2)))
    return branch(3)


def random_input(rng, operators, trial):
    n = rng.randint(1, 8)
    tables, edges = [], []
    for i in range(n):
        head = [rng.randint(-4, 4) for _ in range(4)]
        if i:
            p, a, b = rng.randrange(i), rng.randrange(4), rng.randrange(4)
            op = rng.choice(operators) if trial % 5 else "*"
            edges.append((p, a, op, b))
            # Often force a witness, while other trials can be unsatisfiable.
            if trial % 3 and op != "*":
                difference = {"<": 1, ">": -1, "!=": -2}.get(op, 0)
                head[b] = tables[p][0][a] + difference
        rows = [tuple(head)]
        for _ in range(rng.randrange(3 if n <= 7 else 2)):
            if rng.randrange(4):
                values = (-1_000_000, -2, -1, 0, 1, 2, 1_000_000)
                rows.append(tuple(rng.choice(values) for _ in range(4)))
            else:
                rows.append(rng.choice(rows))
        tables.append(tuple(rows))
    if trial % 31 == 0:
        tables[rng.randrange(n)] = ()
    return tuple(tables), tuple(edges), random_expression(rng, n, trial)


if __name__ == "__main__":
    operators = ("<", "<=", "==", "!=", ">", ">=", "*")
    special_cases(operators)
    rng = Random(26621)
    for i in range(840):
        verify(*random_input(rng, operators, i))
    print("Passed 840 seeded trials, all 49 nested edge pairs and boundary checks.")
