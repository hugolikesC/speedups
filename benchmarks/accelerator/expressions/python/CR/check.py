"""Direct small-product oracle and exact large-product checks."""

import sys
from itertools import product
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


OPS = ("==", "!=", "<", "<=", ">", ">=", "*")


def holds(parent, op, child):
    if op == "==":
        return parent == child
    if op == "!=":
        return parent != child
    if op == "<":
        return parent < child
    if op == "<=":
        return parent <= child
    if op == ">":
        return parent > child
    if op == ">=":
        return parent >= child
    assert op == "*"
    return True


def value(node, rows):
    if type(node) is int:
        return node
    op, a, b = node
    if op == "col":
        return rows[a][b]
    x, y = value(a, rows), value(b, rows)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def oracle(tables, edges, group, expr):
    assert prod(max(len(t), 1) for t in tables) <= 4096
    buckets = {}
    for rows in product(*tables):
        for i, (p, a, op, b) in enumerate(edges, 1):
            if not holds(rows[p][a], op, rows[i][b]):
                break
        else:
            buckets.setdefault(rows[0][group], []).append(value(expr, rows))
    return tuple((k, len(v), sum(v)) for k, v in sorted(buckets.items()))


def expect(args, expected, context=None):
    result = solve(*args)
    assert type(result) is tuple
    assert all(type(row) is tuple and len(row) == 3 and row[1] > 0 and
               all(type(v) is int for v in row) for row in result)
    assert result == expected, (context, result, expected)


def balanced(op, terms):
    if len(terms) == 1:
        return terms[0]
    i = len(terms) // 2
    return op, balanced(op, terms[:i]), balanced(op, terms[i:])


def boundaries():
    # Each parent supplies the left operand. The two equal child keys
    # must cross a strict boundary together.
    parents = ((1, -1, 0, 0), (2, 0, 0, 0), (3, 1, 0, 0))
    children = ((3, 0, 0, 0), (7, 0, 1, 0), (2, 0, -1, 0), (5, 0, 0, 0))
    expected = {
        "==": ((1, 1, 2), (2, 2, 8), (3, 1, 7)),
        "!=": ((1, 3, 15), (2, 2, 9), (3, 3, 10)),
        "<": ((1, 3, 15), (2, 1, 7)),
        "<=": ((1, 4, 17), (2, 3, 15), (3, 1, 7)),
        ">": ((2, 1, 2), (3, 3, 10)),
        ">=": ((1, 1, 2), (2, 3, 10), (3, 4, 17)),
        "*": ((1, 4, 17), (2, 4, 17), (3, 4, 17)),
    }
    for operation, answer in expected.items():
        edges = ((0, 1, operation, 2),)
        expr = ("col", 1, 0)
        expect(((parents, children), edges, 0, expr), answer, operation)
        for parent in parents:
            args = ((parent,) * 2, children), edges, 0, expr
            expect(args, oracle(*args), operation)
    expect((((),), (), 0, 111), ())
    expect(((parents, ()), ((0, 0, "*", 3),), 2, -1), ())
    expect(((parents,), (), 2, -7), ((0, 3, -21),))
    x, y = ("col", 0, 1), ("col", 0, 0)
    expect(((parents,), (), 2, ("*", x, y)), ((0, 3, 2),))
    expect(((parents,), (), 2, ("*", x, x)), ((0, 3, 2),))
    expect(((parents,), (), 2, ("-", ("*", y, x), ("*", x, y))), ((0, 3, 0),))

    # An equality chain permits field substitution even when only a
    # subset of the first table joins.
    rows = ((0, 5, 0, 0), (0, -5, 0, 0), (-1, 0, 0, 0))
    edges = ((0, 1, "==", 2), (1, 2, "==", 0))
    expr = ("*", ("-", ("col", 2, 0), x), ("col", 1, 0))
    expect(((parents, children, rows), edges, 0, expr), ((1, 1, 0), (2, 4, 0)))


def sparse_support():
    # A grandchild drops middle rows before the root drops some of its
    # own. Exercise original and repeated slots, both sweep directions,
    # and a single remaining parent position.
    root = tuple((x, x + 2, x, x % 2) for x in (1, -3, 0, 3, -2, 2, -1))
    settings = ((1, -7, 3, 0), (1, 13, -5, 0))
    guards = ((-2, 5, 0, 0), (2, -3, 0, 0))
    expr = ("+", ("*", ("col", 1, 1), ("col", 2, 1)),
            ("*", ("col", 0, 1), ("col", 3, 1)))
    for repeated in (False, True):
        for keep in ((2,), (1, 3, 5)):
            middle = tuple((i // 2 - 1 if repeated else i - 3, 3 * i - 4, i, int(i in keep))
                           for i in (6, 2, 4, 1, 5, 0, 3))
            for op in OPS:
                edges = ((0, 0, op, 0), (1, 3, "==", 0), (0, 0, "==", 0))
                for possible in (guards, guards[:1]):
                    tables = root, middle, settings, possible
                    args = tables, edges, 3, expr
                    expect(args, oracle(*args), (op, keep, repeated))

    # A small probe domain can discard many child rows. Check both
    # absence and survival under a second comparison on another field.
    leaf = ((-1, 5, 1, 0), (0, -9, 0, 0), (1, 6, 0, 0))
    middle = tuple((i, 4 - i, i % 3 - 1, 0) for i in range(-5, 6))
    test = ("*", ("-", ("col", 1, 1), ("col", 0, 0)), ("col", 2, 1))
    for upper in OPS:
        for lower in OPS:
            edges = ((0, 0, upper, 0), (1, 2, lower, 0))
            args = (root[:3], middle, leaf), edges, 3, test
            expect(args, oracle(*args), (upper, lower))


def mixed_branches():
    # Two independent branches carry nontrivial scalar factors. One has
    # its own filtered descendant. Six binomials span eight term blocks.
    root = ((0, -4, 3, 7), (2, 0, 1, -2), (5, 1, -2, 7))
    branch = tuple((i, i - 4, i + 3, 3 * i + 1) for i in (0, 5, 1, 3, -1, 2))
    free = ((4, 0, -3, 1), (0, 7, -2, 2))
    other = ((0, 6, 2, 0), (1, -2, 1, 3))
    nested = ((0, 3, -5, 7), (0, 3, 1, -1), (1, -1, 9, 0))
    fields = ((0, 2), (1, 1), (1, 3), (2, 2), (3, 1), (4, 2))
    factors = tuple(("-", 11 + k, ("col", i, k)) for i, k in fields)
    expr = balanced("*", factors)
    for op in OPS:
        for length in (2, 6):
            tables = root, branch[:length], free, other, nested
            edges = ((0, 0, op, 0), (1, 2, "*", 0), (0, 3, "*", 1), (3, 0, "!=", 0))
            args = tables, edges, 3, expr
            expect(args, oracle(*args), (op, length))


def large():
    # 2^80 choices, all seven operations, a 48th power in the highest
    # field and a full 95-node expression.
    table = ((3, 7, 9, -1_000_000),) * 1024
    edges = ((0, 0, "==", 0), (0, 3, "<", 0), (2, 0, "<=", 1),
             (2, 1, ">", 0), (3, 1, ">=", 1), (4, 2, "!=", 0), (5, 3, "*", 0))
    expr = balanced("*", (("col", 7, 3),) * 48)
    expect(((table,) * 8, edges, 0, expr), ((3, 1 << 80, (1 << 80) * 10**288),))

    # Each first group admits both child types. Each second group
    # admits only the positive type on all seven branches.
    n = 1024
    table = ((0, -3, 1, 2), (1, 5, -1, 4)) * n
    edges = ((0, 0, "<=", 0),) * 7
    expr = balanced("*", tuple(("col", i, 1) for i in range(8)))
    answer = ((0, n * (2*n)**7, -3 * n * (2*n)**7), (1, n**8, (5*n)**8))
    expect(((table,) * 8, edges, 0, expr), answer)


def random_expr(rng, fields, leaves):
    if leaves == 1:
        if rng.randrange(4):
            return rng.choice(fields)
        return rng.choice((-1_000_000, -2, 0, 1, 3, 1_000_000))
    split = rng.randrange(1, leaves)
    return (rng.choice(("+", "-", "*", "*")),
            random_expr(rng, fields, split),
            random_expr(rng, fields, leaves - split))


def differential():
    covered = set()
    for seed in range(640):
        rng = Random(seed)
        size = rng.randint(1, 6)
        ensure_match = seed % 3 != 0
        domain = (-3, -1, 0, 0, 1, 2, 3)
        if not ensure_match:
            domain += (-1_000_000, 1_000_000)
        tables, edges = [], []
        for i in range(size):
            rows = [[rng.choice(domain) for _ in range(4)] for _ in range(rng.randint(1, 3))]
            if i:
                parent, a, b = rng.randrange(i), rng.randrange(4), rng.randrange(4)
                op = rng.choice(OPS)
                edges.append((parent, a, op, b))
                covered.add(op)
                if ensure_match and op != "*":
                    first = tables[parent][0][a]
                    delta = {"==": 0, "!=": 1, "<": 1, ">": -1,
                             "<=": rng.randrange(2), ">=": -rng.randrange(2)}
                    rows[0][b] = first + delta[op]
            if len(rows) > 1 and rng.randrange(4) == 0:
                rows[-1] = rows[0]
            tables.append(tuple(map(tuple, rows)))
        if seed % 23 == 0:
            tables[rng.randrange(size)] = ()
        fields = tuple(("col", i, k) for i in range(size) for k in range(4))
        if seed % 8 == 0:
            # 64 terms before collecting duplicate products.
            factors = tuple((rng.choice(("+", "-")), rng.choice(fields), rng.choice(fields))
                            for _ in range(6))
            expr = balanced("*", factors)
        elif seed % 11 == 0:
            part = random_expr(rng, fields, 5)
            expr = ("-", part, part)
        else:
            # Eleven leaves allow at most 54 fully distributed terms.
            expr = random_expr(rng, fields, rng.randint(1, 11))
        args = tuple(tables), tuple(edges), rng.randrange(4), expr
        expect(args, oracle(*args), seed)
    assert covered == set(OPS)


if __name__ == "__main__":
    boundaries()
    sparse_support()
    mixed_branches()
    differential()
    large()
