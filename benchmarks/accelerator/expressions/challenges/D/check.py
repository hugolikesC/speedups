"""Bound each fixture and check both the intended and altered comparisons."""

import sys
from itertools import product
from math import prod
from operator import add, eq, ge, gt, le, lt, mul, ne, sub
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases

EXPECTED = {
    "above": ((5, 2, 7),),
    "aboveinclusive": ((5, 4, 15),),
    "below": ((-5, 1, -8), (9, 4, 35)),
    "belowinclusive": ((-5, 3, -4), (9, 5, 70)),
    "extremes": ((-9, 3, 5_000_000_000_000), (8, 2, 0)),
    "between": ((-4, 7, 20),),
    "valley": ((-6, 1, 4), (9, 4, -20)),
    "pruned": (),
}
REL = {"==": eq, "!=": ne, "<": lt, "<=": le, ">": gt, ">=": ge}
OPS = {"+": add, "-": sub, "*": mul}
REVERSE = {"<": ">", ">": "<", "<=": ">=", ">=": "<="}
TIE = {"<": "<=", "<=": "<", ">": ">=", ">=": ">"}


def shape(expr, size):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is type(b) is int and 0 <= a < size and 0 <= b < 4
        return 1, 1, 1
    assert op in OPS
    n, d, t = shape(a, size)
    m, e, u = shape(b, size)
    terms = t * u if op == "*" else t + u
    return n + m + 1, max(d, e) + 1, terms


def validate(tables, edges, group, expr):
    assert type(tables) is tuple and 1 <= len(tables) <= 8
    assert type(group) is int and 0 <= group < 4
    for table in tables:
        assert type(table) is tuple and len(table) <= 16384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
    assert prod(max(1, len(t)) for t in tables) <= 4096
    assert type(edges) is tuple and len(edges) + 1 == len(tables)
    for i, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert type(p) is type(a) is type(b) is int
        assert 0 <= p < i and 0 <= a < 4 and 0 <= b < 4
        assert type(op) is str and (op in REL or op == "*")
    nodes, depth, terms = shape(expr, len(tables))
    assert nodes <= 95 and depth <= 32 and terms <= 64


def value(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    return OPS[op](value(a, rows), value(b, rows))


def enumerate_choices(tables, edges, group, expr):
    groups = {}
    for rows in product(*tables):
        if all(op == "*" or REL[op](rows[p][a], rows[i][b])
               for i, (p, a, op, b) in enumerate(edges, 1)):
            groups.setdefault(rows[0][group], []).append(value(expr, rows))
    return tuple((k, len(v), sum(v)) for k, v in sorted(groups.items()))


def main():
    batch = tuple(cases())
    assert len(batch) == 8 and batch == tuple(cases())
    seen = set()
    mutations = 0
    for case in batch:
        assert type(case) is tuple and len(case) == 5
        name, tables, edges, group, expr = case
        assert type(name) is str and name.isascii() and name.isalpha() and name.islower()
        assert len(name) <= 20 and name not in seen
        seen.add(name)
        validate(tables, edges, group, expr)
        correct = enumerate_choices(tables, edges, group, expr)
        assert correct == EXPECTED[name], (name, correct)
        assert any(edge[2] in REVERSE for edge in edges)
        for j, (p, a, op, b) in enumerate(edges):
            if op in REVERSE:
                for wrong in (REVERSE[op], TIE[op]):
                    changed = edges[:j] + ((p, a, wrong, b),) + edges[j + 1:]
                    assert enumerate_choices(tables, changed, group, expr) != correct
                    mutations += 1
    assert seen == EXPECTED.keys() and mutations == 20
    print("Passed eight exhaustive cases and detected all 20 altered comparisons")


if __name__ == "__main__":
    main()
