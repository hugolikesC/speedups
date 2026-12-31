"""Verify the full case contract and compare exhaustive sums with hand counts."""

import sys
from itertools import product
from math import prod
from operator import eq, ge, gt, le, lt, ne
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


OPS = {"==": eq, "!=": ne, "<": lt, "<=": le, ">": gt, ">=": ge,
       "*": lambda a, b: True}


def inspect_expr(node, count):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 1
    assert type(node) is tuple and len(node) == 3
    op, a, b = node
    assert type(op) is str
    if op == "col":
        assert type(a) is type(b) is int and 0 <= a < count and 0 <= b < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    n, d, t = inspect_expr(a, count)
    m, e, u = inspect_expr(b, count)
    return n + m + 1, max(d, e) + 1, t * u if op == "*" else t + u


def validate(case):
    assert type(case) is tuple and len(case) == 5
    label, tables, edges, group, expr = case
    assert type(label) is str and label.isascii() and label.isalpha()
    assert label.islower() and 1 <= len(label) <= 20
    assert type(tables) is tuple and 1 <= len(tables) <= 8
    assert type(group) is int and 0 <= group < 4
    for table in tables:
        assert type(table) is tuple and len(table) <= 16384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    bound = prod(max(1, len(t)) for t in tables)
    assert bound <= 4096
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    parents = set()
    depths = [0]
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert type(p) is type(a) is type(b) is int
        assert 0 <= p < child and 0 <= a < 4 and 0 <= b < 4
        assert type(op) is str and op in OPS
        parents.add(p)
        depths.append(depths[p] + 1)
        if label == "stranded":
            assert any(OPS[op](x[a], y[b]) for x in tables[p] for y in tables[child])
    assert len({d for i, d in enumerate(depths) if i not in parents}) >= 2
    assert any(edge[0] < i - 1 for i, edge in enumerate(edges, 1))
    nodes, depth, terms = inspect_expr(expr, len(tables))
    assert nodes <= 95 and depth <= 32 and terms <= 64
    if label == "lategate":
        assert bound == 4096 and nodes == 95
    if label == "highfield":
        assert terms == 64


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


def exhaustive(tables, edges, group, expr):
    contributions = {}
    for rows in product(*tables):
        if all(OPS[op](rows[p][a], rows[c][b]) for c, (p, a, op, b) in enumerate(edges, 1)):
            contributions.setdefault(rows[0][group], []).append(value(expr, rows))
    return tuple((k, len(v), sum(v)) for k, v in sorted(contributions.items()))


def check():
    braid = ((-5, 4, 78), (9, 9, -73))
    expected = {
        "braid": braid,
        "reordered": braid,
        "detached": ((-3, 8, -18), (2, 8, 72)),
        "stranded": (),
        "lategate": ((11, 1024, 0), (999, 512, 0)),
        "fork": ((-7, 4, 2 * (31 + 32)),),
        "highfield": ((-12, 12, 12 * 999_999 ** 6),),
        "emptybridge": (),
    }
    batch = tuple(cases())
    assert len(batch) == 8 and batch == tuple(cases())
    answers = {}
    operators = set()
    for case in batch:
        validate(case)
        label, tables, edges, group, expr = case
        assert label not in answers
        operators.update(edge[2] for edge in edges)
        answer = exhaustive(tables, edges, group, expr)
        assert answer == expected[label], (label, answer, expected[label])
        answers[label] = answer
    assert answers == expected and operators == set(OPS)


if __name__ == "__main__":
    check()
    print("All eight uneven trees passed contract and exhaustive checks.")
