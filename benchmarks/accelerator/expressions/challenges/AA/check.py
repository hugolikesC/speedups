"""Verify fixture limits and evaluate every physical combination."""

import operator
import re
import sys
from itertools import product
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


JOINS = {"==": operator.eq, "!=": operator.ne, "<": operator.lt, "<=": operator.le,
         ">": operator.gt, ">=": operator.ge, "*": lambda _a, _b: True}
OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def inspect(node, size):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 1
    assert type(node) is tuple and len(node) == 3
    op, a, b = node
    assert type(op) is str
    if op == "col":
        assert type(a) is type(b) is int and 0 <= a < size and 0 <= b < 4
        return 1, 1, 1
    assert op in OPS
    na, da, ta = inspect(a, size)
    nb, db, tb = inspect(b, size)
    terms = ta * tb if op == "*" else ta + tb
    return 1 + na + nb, 1 + max(da, db), terms


def validate(tables, edges, group, expr):
    assert type(tables) is tuple and 1 <= len(tables) <= 8
    assert type(group) is int and 0 <= group < 4
    for table in tables:
        assert type(table) is tuple and len(table) <= 16_384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    assert prod(max(1, len(t)) for t in tables) <= 4096
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for c, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert type(p) is type(a) is type(b) is int and 0 <= p < c
        assert 0 <= a < 4 and 0 <= b < 4
        assert type(op) is str and op in JOINS
    nodes, depth, terms = inspect(expr, len(tables))
    assert nodes <= 95 and depth <= 32 and terms <= 64
    return nodes, terms


def value(node, rows):
    if type(node) is int:
        return node
    op, x, y = node
    if op == "col":
        return rows[x][y]
    return OPS[op](value(x, rows), value(y, rows))


def enumerate_groups(tables, edges, group, expr):
    groups = {}
    for rows in product(*tables):
        if all(JOINS[op](rows[p][a], rows[c][b]) for c, (p, a, op, b) in enumerate(edges, 1)):
            key = rows[0][group]
            groups.setdefault(key, []).append(value(expr, rows))
    return tuple((key, len(xs), sum(xs)) for key, xs in sorted(groups.items()))


def main():
    expected = {
        "literal_zero": ((-3, 4, 0), (2, 1, 0)),
        "tied_prefix": ((-1, 1, 3), (5, 3, 0), (6, 3, 0), (20, 5, 0), (40, 4, -5)),
        "suffix_square": ((-4, 1, 0), (5, 3, 21), (8, 3, 18)),
        "double_exclusion": ((1, 2, -20), (2, 2, 10), (3, 2, 0), (4, 3, 0), (9, 4, 0)),
        "unused_after_fold": ((-1, 9, 81), (0, 3, -15), (7, 9, 54)),
        "nested_signs": ((-3, 4, 0), (2, 1, -12), (4, 2, 0), (8, 4, 0)),
        "small_residual": ((-101, 2, 0), (8, 1, -3), (101, 2, 0)),
        "sixth_power": ((-2, 256, 0), (1, 1024, 65_536)),
    }
    batch = tuple(cases())
    assert len(batch) == 8 and batch == tuple(cases())
    labels, operators = set(), set()
    for case in batch:
        assert type(case) is tuple and len(case) == 5
        label, tables, edges, group, expr = case
        assert type(label) is str and re.fullmatch(r"[a-z][a-z_]{1,30}", label)
        assert label not in labels
        labels.add(label)
        nodes, terms = validate(tables, edges, group, expr)
        operators.update(edge[2] for edge in edges)
        if label == "small_residual":
            assert nodes == 95
        if label == "sixth_power":
            assert terms == 64
        actual = enumerate_groups(tables, edges, group, expr)
        assert actual == expected[label], (label, actual)
    assert labels == expected.keys() and operators == JOINS.keys()
    print("All eight examples and all seven join operators passed.")


if __name__ == "__main__":
    main()
