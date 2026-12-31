"""Differential and algebraic checks for grouped comparison joins."""

import sys
from itertools import product
from math import prod
from operator import eq, ge, gt, le, lt, ne
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


OPS = {"==": eq, "<": lt, "<=": le, ">": gt, ">=": ge, "!=": ne,
       "*": lambda x, y: True}


def evaluate(expression, selection):
    if type(expression) is int:
        return expression
    op, left, right = expression
    if op == "col":
        return selection[left][right]
    x = evaluate(left, selection)
    y = evaluate(right, selection)
    if op == "-":
        return x - y
    if op == "+":
        return x + y
    assert op == "*"
    return x * y


def oracle(tables, edges, group, expr):
    assert prod(map(len, tables)) <= 4096
    sums = {}
    for chosen in product(*tables):
        for index, (parent, a, op, b) in enumerate(edges, 1):
            if not OPS[op](chosen[parent][a], chosen[index][b]):
                break
        else:
            label = chosen[0][group]
            sums.setdefault(label, []).append(evaluate(expr, chosen))
    return tuple((k, len(values), sum(values)) for k, values in sorted(sums.items()))


def verify(tables, edges, group, expr, expected=None):
    if expected is None:
        expected = oracle(tables, edges, group, expr)
    actual = solve(tables, edges, group, expr)
    assert type(actual) is tuple
    for triple in actual:
        assert type(triple) is tuple and len(triple) == 3
        assert all(type(v) is int for v in triple) and triple[1] > 0
    assert actual == expected, (edges, group, expr, expected, actual)
    return actual


def col(i, j):
    return "col", i, j


def times(parts):
    if len(parts) == 1:
        return parts[0]
    mid = len(parts) // 2
    return "*", times(parts[:mid]), times(parts[mid:])


def boundaries():
    root = ((2, 0, 1, -7),)
    child = ((0, 1, 3, 100), (0, 1, 2, 10), (0, 1, 1, 1), (0, 1, 2, 20))
    # The parent is the LEFT operand. Both equal keys must cross together.
    answers = {"==": (2, 30), "<": (1, 100), "<=": (3, 130),
               ">": (1, 1), ">=": (3, 31), "!=": (2, 101), "*": (4, 131)}
    for op, pair in answers.items():
        edges = ((0, 0, op, 2),)
        assert verify((root, child), edges, 3, col(1, 3)) == ((-7, *pair),)
        more = ((4, 0, 3, 5), (-2, 3, 2, 0), (2, 1, 2, -7)) + root
        verify((more, child), edges, 3, ("*", col(0, 1), col(1, 3)))
        verify((more, child), edges, 3, 0)
        verify((root, ()), edges, 1, -3)
    verify(((),), (), 0, 1)
    verify((child,), (), 2, ("-", col(0, 2), col(0, 2)))
    # A detached component can be empty although none of its tables are.
    assert verify((root,) * 3, ((0, 0, "*", 1), (1, 0, "<", 0)), 2, 7) == ()


def nested_order():
    # Reordering the middle table must carry along all its own child weights.
    rows = (
        ((-5, 3, 0, -8), (1, 1, 1, 5), (3, -3, 0, 2), (5, 9, 1, -8)),
        ((3, 5, 7, 0), (-5, 4, 1, -1), (1, 2, 7, 0), (1, -4, 3, 0)),
        ((-9, 3, 5, 1), (8, 7, 0, 7), (7, -1, 2, 4), (3, 1, 7, 7)),
    )
    base = ("*", ("+", col(0, 1), col(1, 1)), ("-", col(2, 0), 3))
    formula = ("+", ("*", base, base), ("*", col(0, 2), col(2, 3)))
    for outer in OPS:
        for inner in OPS:
            edges = ((0, 0, outer, 0), (1, 2, inner, 1))
            answer = verify(rows, edges, 3, formula)
            reverse = tuple(tuple(reversed(table)) for table in rows)
            assert verify(reverse, edges, 3, formula) == answer


def shared_terms():
    data = tuple(((1, -1, i + 2, -i), (1, 3, -i, i + 1)) for i in range(8))
    edges = ((0, 0, "==", 0), (0, 2, ">", 1), (1, 1, "!=", 1),
             (2, 2, "*", 0), (4, 0, ">=", 0), (4, 3, "*", 1), (6, 0, "<=", 0))
    # Reuse lower powers with several root factors, including a constant.
    pair = ("*", col(1, 1), col(3, 2))
    expr = ("*", ("+", pair, col(2, 3)), ("-", ("+", col(0, 3), col(0, 2)), 4))
    verify(data, edges, 0, expr)
    factors = tuple(("+", col(i, 2), col(i + 1, 1)) for i in range(6))
    verify(data, edges, 3, times(factors))
    star = tuple((0, 0, "==", 0) for _ in range(7))
    verify(data, star, 3, times(factors))
    verify(data, star, 3, ("-", ("*", pair, 3), ("*", 3, pair)))
    # 95 nodes, including 48 copies of the same field at the highest index.
    verify(data, star, 1, times((col(7, 3),) * 48))


def large():
    count = 512 ** 8
    assert count > 2 ** 64
    rows = (((3, 3, -2, 0),) * 512,) * 8
    edges = ((0, 0, "==", 1), (0, 2, "<", 0), (1, 3, "<=", 1),
             (1, 0, ">", 3), (2, 0, ">=", 1), (2, 2, "!=", 3), (4, 1, "*", 2))
    formula = ("*", ("+", ("*", col(3, 2), col(4, 2)), col(5, 0)),
               ("-", col(6, 3), col(7, 1)))
    verify(rows, edges, 0, formula, ((3, count, -21 * count),))

    m = 1_000_000
    signed = (((m, 0, -7, 1), (-m, 0, -7, 1)) * 256,) * 8
    cross = tuple((i, 0, "*", 0) for i in range(7))
    difference = ("-", col(0, 0), col(1, 0))
    verify(signed, cross, 2, ("*", difference, difference), ((-7, count, 2 * m * m * count),))
    verify(signed, cross, 2, times((col(7, 0),) * 48), ((-7, count, m ** 48 * count),))
    verify(signed, cross, 2, col(3, 0), ((-7, count, 0),))


def seeded(seed):
    rng = Random(seed)
    n = rng.randint(1, 8)
    domain = rng.choice(((0, 0, 0, -1, 2), (-1_000_000, 1_000_000, 0), (-2, -1, 1, 2)))
    tables = []
    for _ in range(n):
        rows = []
        for _ in range(rng.randint(1, 3)):
            if rows and rng.randrange(4) == 0:
                rows.append(rng.choice(rows))
            else:
                rows.append(tuple(rng.choice(domain) for _ in range(4)))
        tables.append(tuple(rows))
    if seed % 23 == 0:
        tables[rng.randrange(n)] = ()
    if prod(map(len, tables)) > 4096:
        tables[0] = tables[0][:1]
    edges = tuple((rng.randrange(c), rng.randrange(4), rng.choice(tuple(OPS)), rng.randrange(4))
                  for c in range(1, n))

    def tree(leaves):
        if leaves == 1:
            if rng.randrange(4) == 0:
                return rng.choice(domain)
            return col(rng.randrange(n), rng.randrange(4))
        split = rng.randrange(1, leaves)
        return rng.choice(("+", "-", "*", "*")), tree(split), tree(leaves - split)

    # Eleven leaves can distribute into at most 54 terms.
    expr = tree(rng.randint(1, 11))
    if seed % 11 == 0:
        x = tree(4)
        expr = ("-", x, x) if seed % 2 else ("*", x, x)
    verify(tuple(tables), edges, rng.randrange(4), expr)


if __name__ == "__main__":
    boundaries()
    nested_order()
    shared_terms()
    large()
    for seed in range(1024):
        seeded(seed)
    print("Passed orientation, sharing, wide integer and 1024 seeded checks.")
