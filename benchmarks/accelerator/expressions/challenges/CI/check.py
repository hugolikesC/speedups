"""Validate all inputs and compare direct enumeration to hand-derived totals."""

import sys
from itertools import product
from math import prod
from operator import add, eq, ge, gt, le, lt, mul, ne, sub
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


COMPARE = {"==": eq, "!=": ne, "<": lt, "<=": le, ">": gt, ">=": ge,
           "*": lambda a, b: True}
OPS = {"+": add, "-": sub, "*": mul}


def check_tree(node, fields):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 1
    assert type(node) is tuple and len(node) == 3
    op, a, b = node
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < len(fields)
        assert type(b) is int and 0 <= b <= 3
        fields[a].add(b)
        return 1, 1, 1
    assert op in OPS
    n, h, t = check_tree(a, fields)
    m, k, s = check_tree(b, fields)
    return n + m + 1, max(h, k) + 1, t * s if op == "*" else t + s


def scalar(node, rows):
    if type(node) is int:
        return node
    op, a, b = node
    if op == "col":
        return rows[a][b]
    return OPS[op](scalar(a, rows), scalar(b, rows))


def enumerate_tiny(tables, edges, group, expr):
    groups = {}
    for rows in product(*tables):
        if all(COMPARE[op](rows[parent][a], rows[child][b])
               for child, (parent, a, op, b) in enumerate(edges, 1)):
            label = rows[0][group]
            count, amount = groups.get(label, (0, 0))
            groups[label] = count + 1, amount + scalar(expr, rows)
    return tuple((key, *groups[key]) for key in sorted(groups))


def check():
    expected = {
        "quartet": ((-4, 2, -4), (0, 1, 0), (4, 2, 4)),
        "fork": ((1, 6, -48),),
        "blocked": (),
        "thresholds": ((1, 12 + 8, 12 + 2 * 8),),
        "middle": ((-3, 4, 0), (5, 1, 96)),
        "extremes": ((9, 6, 4 * 1_000_000**4),),
        "cube": ((-2, 1, -8), (2, 20, 4 * 10**3 + 16 * 2**3)),
        "payload": ((1, 6, 2 * (-12) + 54),),
    }
    batch = tuple(cases())
    assert len(batch) == 8 and batch == tuple(cases())
    labels, seen_ops = set(), set()
    for case in batch:
        assert type(case) is tuple and len(case) == 5
        label, tables, edges, group, expr = case
        assert type(label) is str and label.isascii() and label.isalpha()
        assert label.islower() and len(label) <= 24 and label not in labels
        labels.add(label)
        assert type(tables) is tuple and 1 <= len(tables) <= 8
        for table in tables:
            assert type(table) is tuple and len(table) <= 16384
            for row in table:
                assert type(row) is tuple and len(row) == 4
                assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
        assert prod(max(1, len(t)) for t in tables) <= 4096
        assert type(group) is int and 0 <= group <= 3
        assert type(edges) is tuple and len(edges) == len(tables) - 1
        joins = [set() for _ in tables]
        for i, edge in enumerate(edges, 1):
            assert type(edge) is tuple and len(edge) == 4
            parent, a, op, b = edge
            assert all(type(x) is int for x in (parent, a, b))
            assert 0 <= parent < i and 0 <= a <= 3 and 0 <= b <= 3
            assert type(op) is str and op in COMPARE
            seen_ops.add(op)
            if op != "*":
                joins[parent].add(a)
                joins[i].add(b)
        fields = [set() for _ in tables]
        nodes, depth, terms = check_tree(expr, fields)
        assert nodes <= 95 and depth <= 32 and terms <= 64
        assert any(len(f) == 4 and (len(tables) == 1 or f == j)
                   for f, j in zip(fields, joins))
        if label == "cube":
            assert terms == 64
        if label == "blocked":
            for index in range(4):
                assert any(all(COMPARE[op](row[a], tables[i][0][b])
                               for i, (_, a, op, b) in enumerate(edges, 1)
                               if i != index + 1) for row in tables[0])
        answer = enumerate_tiny(tables, edges, group, expr)
        assert answer == expected[label], (label, answer, expected[label])
    assert labels == set(expected) and seen_ops == set(COMPARE)


if __name__ == "__main__":
    check()
    print("All eight cases match the independent expected results")
