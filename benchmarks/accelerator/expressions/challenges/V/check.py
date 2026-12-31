"""Check the challenge contract and enumerate all legal physical choices."""

import operator
import sys
from itertools import product
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


COMPARE = {
    "==": operator.eq, "!=": operator.ne, "<": operator.lt, "<=": operator.le,
    ">": operator.gt, ">=": operator.ge, "*": lambda x, y: True,
}
ARITHMETIC = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def shape(expr, sources, fields):
    if type(expr) is int:
        assert abs(expr) <= 1000000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < sources
        assert type(b) is int and 0 <= b < 4
        fields.add(a)
        return 1, 1, 1
    assert op in ARITHMETIC
    na, da, ta = shape(a, sources, fields)
    nb, db, tb = shape(b, sources, fields)
    terms = ta * tb if op == "*" else ta + tb
    return na + nb + 1, max(da, db) + 1, terms


def validate(tables, edges, group, expr):
    assert type(tables) is tuple and 1 <= len(tables) <= 8
    assert type(group) is int and 0 <= group < 4
    for table in tables:
        assert type(table) is tuple and len(table) <= 16384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1000000 for x in row)
    assert prod(max(1, len(t)) for t in tables) <= 4096
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    unrestricted = set()
    for i, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert all(type(x) is int for x in (p, a, b))
        assert 0 <= p < i and 0 <= a < 4 and 0 <= b < 4
        assert type(op) is str and op in COMPARE
        if op == "*":
            unrestricted.add(i)
    fields = set()
    nodes, depth, terms = shape(expr, len(tables), fields)
    assert nodes <= 95 and depth <= 32 and terms <= 64
    assert fields & unrestricted


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, x, y = expr
    if op == "col":
        return rows[x][y]
    return ARITHMETIC[op](evaluate(x, rows), evaluate(y, rows))


def exhaustive(tables, edges, group, expr):
    found = {}
    for rows in product(*tables):
        if all(COMPARE[op](rows[p][a], rows[i][b])
               for i, (p, a, op, b) in enumerate(edges, 1)):
            found.setdefault(rows[0][group], []).append(evaluate(expr, rows))
    return tuple((key, len(items), sum(items)) for key, items in sorted(found.items()))


def main():
    expected = {
        "paired": ((-4, 2, -36), (5, 4, 48)),
        "swapped": ((-4, 2, 36), (5, 4, -48)),
        "tiedrange": ((3, 14, 13), (8, 7, 10)),
        "absent": (),
        "nested": ((5, 6, 294), (9, 6, 860)),
        "siblings": ((5, 9, 48), (6, 9, -60), (7, 9, 0)),
        "power": ((-7, 10, 6 * 10**288),),
        "wide": ((-1000000, 2048, 23328), (1000000, 2048, 23328)),
    }
    entries = tuple(cases())
    assert len(entries) == 8 and entries == tuple(cases())
    labels, operators = set(), set()
    for entry in entries:
        assert type(entry) is tuple and len(entry) == 5
        name, tables, edges, group, expr = entry
        assert type(name) is str and name.isascii() and name.isalpha()
        assert name.islower() and len(name) <= 20 and name not in labels
        labels.add(name)
        validate(tables, edges, group, expr)
        operators.update(edge[2] for edge in edges)
        result = exhaustive(tables, edges, group, expr)
        assert result == expected[name], (name, result)
    assert labels == set(expected) and operators == set(COMPARE)
    print("All eight fixtures passed contract and exhaustive checks")


if __name__ == "__main__":
    main()
