"""Validate and enumerate eight small trees without any join indexes."""

from itertools import product
from math import prod
from operator import eq, ge, gt, le, lt, ne
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


OPS = {"==": eq, "!=": ne, "<": lt, "<=": le, ">": gt, ">=": ge}
EXPECTED = {
    "hinge": ((0, 18, 12),),
    "zigzag": ((-1, 8, 4), (0, 5, 4)),
    "fork": ((-6, 2, 10), (9, 9, -10)),
    "extremes": ((-1_000_000, 4, 4 * 10**24),),
    "blocked": (),
    "released": ((-8, 2, 0),),
    "braid": ((5, 39, 69),),
    "cubed": ((-1, 27, 160), (0, 90, 384), (1, 15, 120)),
}


def shape(node, tables):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 1
    assert type(node) is tuple and len(node) == 3
    op, left, right = node
    assert type(op) is str
    if op == "col":
        assert type(left) is int and 0 <= left < len(tables)
        assert type(right) is int and 0 <= right < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    sa, da, ta = shape(left, tables)
    sb, db, tb = shape(right, tables)
    return sa + sb + 1, max(da, db) + 1, ta * tb if op == "*" else ta + tb


def validate(tables, edges, group, expr):
    assert type(tables) is tuple and 1 <= len(tables) <= 8
    assert type(group) is int and 0 <= group < 4
    for table in tables:
        assert type(table) is tuple and len(table) <= 16384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    assert prod(max(1, len(table)) for table in tables) <= 4096
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert type(p) is int and 0 <= p < child
        assert type(a) is int and 0 <= a < 4
        assert type(b) is int and 0 <= b < 4
        assert type(op) is str and (op in OPS or op == "*")
    assert {"<", "<=", ">", ">="} <= {e[2] for e in edges}
    nodes, depth, terms = shape(expr, tables)
    assert nodes <= 95 and depth <= 32 and terms <= 64


def value(node, rows):
    if type(node) is int:
        return node
    op, x, y = node
    if op == "col":
        return rows[x][y]
    a, b = value(x, rows), value(y, rows)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    assert op == "*"
    return a * b


def exhaustive(tables, edges, group, expr):
    groups = {}
    for rows in product(*tables):
        for child, (parent, a, op, b) in enumerate(edges, 1):
            if op != "*" and not OPS[op](rows[parent][a], rows[child][b]):
                break
        else:
            groups.setdefault(rows[0][group], []).append(value(expr, rows))
    return tuple((k, len(v), sum(v)) for k, v in sorted(groups.items()))


def check():
    items = tuple(cases())
    assert len(items) == 8 and items == tuple(cases())
    seen = set()
    toggle = {"<": "<=", "<=": "<", ">": ">=", ">=": ">"}
    for item in items:
        assert type(item) is tuple and len(item) == 5
        label, tables, edges, group, expr = item
        assert type(label) is str and label.isascii() and label.isalpha()
        assert label.islower() and len(label) <= 16 and label not in seen
        seen.add(label)
        validate(tables, edges, group, expr)
        actual = exhaustive(tables, edges, group, expr)
        assert actual == EXPECTED[label], (label, actual)
        reverse = tuple(t[::-1] for t in tables)
        assert exhaustive(reverse, edges, group, expr) == actual
        if label in ("hinge", "blocked"):
            for i, (p, a, op, b) in enumerate(edges):
                # Every boundary matters in the star. Every edge is
                # necessary for the contradiction in the blocked chain.
                alternative = toggle[op] if label == "hinge" else "*"
                changed = edges[:i] + ((p, a, alternative, b),) + edges[i + 1:]
                assert exhaustive(tables, changed, group, expr) != actual
    assert seen == set(EXPECTED)


if __name__ == "__main__":
    check()
