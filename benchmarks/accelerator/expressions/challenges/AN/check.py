"""Validate the eight fixtures and compare every group with hand counts."""

from itertools import product
from math import prod
import operator
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


EXPECTED = {
    "emptyroot": (),
    "emptyfactor": (),
    "copies": ((-2, 3, 27), (7, 12, 0)),
    "emptybridge": (),
    "bridge": ((20, 5, -17), (30, 1, 4)),
    "cancelled": ((7, 3, 5), (9, 3, 12), (11, 3, 0)),
    "disjoint": (),
    "constant": (
        (-1000000, 896, -896000000),
        (0, 448, -448000000),
        (1000000, 448, -448000000),
    ),
}

TEST = {
    "==": operator.eq, "!=": operator.ne,
    "<": operator.lt, "<=": operator.le,
    ">": operator.gt, ">=": operator.ge,
}
ARITH = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def integer(value, lo=-1000000, hi=1000000):
    assert type(value) is int and lo <= value <= hi, value


def expression(tree, n, depth=1):
    """Return the number of nodes and terms before collecting duplicates."""
    assert depth <= 32
    if type(tree) is int:
        integer(tree)
        return 1, 1
    assert type(tree) is tuple and len(tree) == 3
    op, a, b = tree
    assert type(op) is str
    if op == "col":
        integer(a, 0, n - 1)
        integer(b, 0, 3)
        return 1, 1
    assert op in ARITH
    na, ta = expression(a, n, depth + 1)
    nb, tb = expression(b, n, depth + 1)
    return 1 + na + nb, ta * tb if op == "*" else ta + tb


def validate(tables, edges, group, expr):
    assert type(tables) is tuple and 1 <= len(tables) <= 8
    for table in tables:
        assert type(table) is tuple and len(table) <= 16384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            for field in row:
                integer(field)
    assert prod(max(1, len(table)) for table in tables) <= 4096
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        parent, a, op, b = edge
        integer(parent, 0, child - 1)
        integer(a, 0, 3)
        integer(b, 0, 3)
        assert type(op) is str and (op == "*" or op in TEST)
    integer(group, 0, 3)
    nodes, terms = expression(expr, len(tables))
    assert nodes <= 95 and terms <= 64


def value(tree, rows):
    if type(tree) is int:
        return tree
    op, a, b = tree
    if op == "col":
        return rows[a][b]
    return ARITH[op](value(a, rows), value(b, rows))


def enumerate_small(tables, edges, group, expr):
    validate(tables, edges, group, expr)
    buckets = {}
    for rows in product(*tables):
        if all(op == "*" or TEST[op](rows[p][a], rows[i][b])
               for i, (p, a, op, b) in enumerate(edges, 1)):
            buckets.setdefault(rows[0][group], []).append(value(expr, rows))
    return tuple((k, len(v), sum(v)) for k, v in sorted(buckets.items()))


def main():
    fixtures = tuple(cases())
    assert len(fixtures) == 8 and fixtures == tuple(cases())
    inputs = {}
    ops = set()
    for case in fixtures:
        assert type(case) is tuple and len(case) == 5
        name, tables, edges, group, expr = case
        assert type(name) is str and re.fullmatch("[a-z]{1,24}", name)
        assert name in EXPECTED and name not in inputs
        inputs[name] = case[1:]
        actual = enumerate_small(*inputs[name])
        assert actual == EXPECTED[name], (name, actual, EXPECTED[name])
        ops.update(edge[2] for edge in edges)
    assert inputs.keys() == EXPECTED.keys()
    assert ops == set(TEST) | {"*"}

    # Check the effect of removing or restoring duplicate physical rows.
    (root, prices, copies), edges, group, expr = inputs["copies"]
    assert ((root, prices, ()), edges, group, expr) == inputs["emptyfactor"]
    assert enumerate_small((root, prices, copies[:1]), edges, group, expr) == (
        (-2, 1, 9), (7, 4, 0)
    )
    (root, middle, leaf), edges, group, expr = inputs["bridge"]
    assert ((root, (), leaf), edges, group, expr) == inputs["emptybridge"]
    assert enumerate_small((root, middle[1:], leaf), edges, group, expr) == (
        (20, 3, -9), (30, 1, 4)
    )

    tables, edges, group, _ = inputs["cancelled"]
    assert enumerate_small(tables, edges, group, ("col", 0, 2)) == EXPECTED["cancelled"]

    # Each child alone admits one selection, but there is no shared root row.
    tables, edges, group, expr = inputs["disjoint"]
    for child, edge in zip(tables[1:], edges):
        assert enumerate_small((tables[0], child), (edge,), group, expr) == ((7, 1, 22),)
    print("All eight cases and five variations passed.")


if __name__ == "__main__":
    main()
