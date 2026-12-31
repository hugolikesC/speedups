"""Check schema, arithmetic limits and every hand-calculated group result."""

from itertools import product
from math import prod
from operator import add, eq, ge, gt, le, lt, mul, ne, sub
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


MATCH = {"==": eq, "!=": ne, "<": lt, "<=": le, ">": gt, ">=": ge, "*": lambda x, y: True}
OPS = {"+": add, "-": sub, "*": mul}
EXPECTED = {
    "switched": ((-7, 3, 0), (4, 3, 10)),
    "tied": ((-5, 3, 3), (3, 3, 0)),
    "basefee": ((-1, 1, -2), (6, 4, 16)),
    "excluded": ((10, 5, 0), (11, 3, 26)),
    "siblings": ((-4, 6, -6), (9, 6, 10)),
    "nested": ((-1, 5, -18), (1, 5, -8)),
    "binarykey": ((-1_000_000, 5, 0), (1_000_000, 1, 0)),
    "squared": ((-3, 1024, 6144), (5, 1024, 3072)),
}


def shape(expr, tables, references):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < len(tables)
        assert type(b) is int and 0 <= b < 4
        references.add((a, b))
        return 1, 1, 1
    assert op in OPS
    l, h, u = shape(a, tables, references)
    r, k, v = shape(b, tables, references)
    return 1 + l + r, 1 + max(h, k), u * v if op == "*" else u + v


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    return OPS[op](evaluate(a, rows), evaluate(b, rows))


def check(case):
    assert type(case) is tuple and len(case) == 5
    label, tables, edges, group, expr = case
    assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
    assert 1 <= len(label) <= 32
    assert type(tables) is tuple and 1 <= len(tables) <= 8
    for table in tables:
        assert type(table) is tuple and len(table) <= 16384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
    assert prod(max(1, len(t)) for t in tables) <= 4096
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    assert type(group) is int and 0 <= group < 4
    parents = set()
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        parent, a, op, b = edge
        assert type(op) is str and op in MATCH
        assert all(type(x) is int for x in (parent, a, b))
        assert 0 <= parent < child and 0 <= a < 4 and 0 <= b < 4
        parents.add(parent)
    references = set()
    nodes, depth, terms = shape(expr, tables, references)
    assert nodes <= 95 and depth <= 32 and terms <= 64
    assert any(t != 0 and t in parents and {row[k] for row in tables[t]} <= {0, 1}
               for t, k in references)

    totals = {}
    for rows in product(*tables):
        if all(MATCH[op](rows[p][a], rows[i][b])
               for i, (p, a, op, b) in enumerate(edges, 1)):
            key = rows[0][group]
            n, subtotal = totals.get(key, (0, 0))
            totals[key] = n + 1, subtotal + evaluate(expr, rows)
    actual = tuple((k, *totals[k]) for k in sorted(totals))
    assert actual == EXPECTED[label], (label, actual)


if __name__ == "__main__":
    batch = tuple(cases())
    assert batch == tuple(cases()) and len(batch) == 8
    for case in batch:
        check(case)
    assert {case[0] for case in batch} == set(EXPECTED)
    assert {edge[2] for case in batch for edge in case[2]} == set(MATCH)
    print("Passed eight exact group checks and all seven edge operators")
