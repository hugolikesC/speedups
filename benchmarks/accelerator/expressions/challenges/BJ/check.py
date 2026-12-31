"""Check the contract and enumerate physical row choices for the eight examples."""

import sys
from itertools import product
from math import prod
from operator import eq, ge, gt, le, lt, ne
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


COMPARE = {"==": eq, "!=": ne, "<": lt, "<=": le, ">": gt, ">=": ge}


def shape(node, sources):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 1
    assert type(node) is tuple and len(node) == 3
    op, a, b = node
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < sources
        assert type(b) is int and 0 <= b < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    na, da, ta = shape(a, sources)
    nb, db, tb = shape(b, sources)
    return na + nb + 1, max(da, db) + 1, ta * tb if op == "*" else ta + tb


def validate(tables, edges, group, expr):
    assert type(tables) is tuple and 1 <= len(tables) <= 8
    for table in tables:
        assert type(table) is tuple and len(table) <= 16384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    assert prod(max(1, len(t)) for t in tables) <= 4096
    assert type(group) is int and 0 <= group < 4
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert all(type(x) is int for x in (p, a, b))
        assert 0 <= p < child and 0 <= a < 4 and 0 <= b < 4
        assert type(op) is str and (op == "*" or op in COMPARE)
    assert any(p == 0 and a == group and op != "*" for p, a, op, _ in edges)
    nodes, depth, terms = shape(expr, len(tables))
    assert nodes <= 95 and depth <= 32 and terms <= 64


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    x, y = evaluate(a, rows), evaluate(b, rows)
    if op == "*":
        return x * y
    return x + y if op == "+" else x - y


def enumerate_answers(tables, edges, group, expr):
    buckets = {}
    for rows in product(*tables):
        for i, (p, a, op, b) in enumerate(edges, 1):
            if op != "*" and not COMPARE[op](rows[p][a], rows[i][b]):
                break
        else:
            key = rows[0][group]
            buckets.setdefault(key, []).append(evaluate(expr, rows))
    return tuple((k, len(v), sum(v)) for k, v in sorted(buckets.items()))


def check():
    expected = {
        "duplicates": ((-3, 1, -35), (4, 6, 18)),
        "split": ((-9, 1, -10), (7, 3, 93)),
        "brackets": ((1, 6, 8), (2, 3, 4)),
        "gaps": (
            (-1_000_000, 2, -3_000_010_000_000), (-1, 2, -3_000_010),
            (0, 2, 0), (1, 2, 3_000_010), (4, 4, 24_000_080), (10, 2, 29_999_900),
        ),
        "exclude": ((-1, 3, 7), (0, 2, 14), (1, 2, 0), (2, 3, 7)),
        "relay": ((-2, 6, 11), (0, 5, -3), (2, 1, -1), (3, 1, 0)),
        "independent": ((0, 3, -9), (1, 12, -36)),
        "extremes": ((-1_000_000, 256, -512 * 10**18), (1_000_000, 256, 512 * 10**18)),
    }
    examples = tuple(cases())
    assert len(examples) == 8 and examples == tuple(cases())
    for example in examples:
        assert type(example) is tuple and len(example) == 5
        label, tables, edges, group, expr = example
        assert type(label) is str and label.isascii() and label.islower() and label in expected
        validate(tables, edges, group, expr)
        actual = enumerate_answers(tables, edges, group, expr)
        assert actual == expected.pop(label), (label, actual)
    assert not expected
    assert {case[3] for case in examples} == {0, 1, 2, 3}
    assert {edge[2] for case in examples for edge in case[2]} == set(COMPARE) | {"*"}


if __name__ == "__main__":
    check()
    print("All eight grouped join examples passed")
