"""Enumerate the small challenge inputs and verify their hand totals."""

from itertools import product
from math import prod
from operator import add, eq, ge, gt, le, lt, mul, ne, sub
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


COMPARE = {"==": eq, "!=": ne, ">": gt, ">=": ge, "<": lt, "<=": le, "*": None}
ARITHMETIC = {"+": add, "-": sub, "*": mul}
M = 1000000
EXPECTED = {
    "split": (),
    "crossed": ((-30, 9, -18), (80, 2, -6)),
    "gaps": ((-100, 9, 54), (100, 8, 48)),
    "exclude": ((-300, 11, -22), (700, 13, -26), (1000, 12, -24)),
    "orphan": ((13, 15, -9), (19, 3, 0)),
    "limits": (
        (-41, 3, 2 * (2 * M)**6 + (M + 5)**6),
        (0, 2, 2 * (2 * M)**6),
        (41, 6, 4 * (M + 1)**6 + 2 * (2 * M)**6),
    ),
    "omitted": ((-7, 18, 12), (7, 24, 0)),
    "branches": ((-303, 4, -36), (-101, 24, -456), (101, 24, -264), (303, 144, -3024)),
}


def shape(expr, width):
    if type(expr) is int:
        assert -M <= expr <= M
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < width
        assert type(b) is int and 0 <= b < 4
        return 1, 1, 1
    assert op in ARITHMETIC
    ln, ld, lt_count = shape(a, width)
    rn, rd, rt_count = shape(b, width)
    terms = lt_count * rt_count if op == "*" else lt_count + rt_count
    return ln + rn + 1, 1 + max(ld, rd), terms


def validate(tables, edges, group, expr):
    assert type(tables) is tuple and 1 <= len(tables) <= 8
    for table in tables:
        assert type(table) is tuple and len(table) <= 16384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -M <= x <= M for x in row)
    assert prod(max(1, len(t)) for t in tables) <= 4096
    assert type(group) is int and 0 <= group < 4
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    root_labels = {r[group] for r in tables[0]}
    child_sets = []
    for i, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert all(type(x) is int for x in (p, a, b))
        assert 0 <= p < i and 0 <= a < 4 and 0 <= b < 4
        assert type(op) is str and op in COMPARE
        if p == 0:
            labels = {row[b] for row in tables[i]}
            assert root_labels.isdisjoint(labels)
            assert all(labels.isdisjoint(s) for s in child_sets)
            child_sets.append(labels)
    assert len(child_sets) >= 2
    _, a, op, b = edges[0]
    fanout = {sum(COMPARE[op](r[a], s[b]) for s in tables[1]) for r in tables[0]}
    assert len(fanout) > 1
    nodes, depth, terms = shape(expr, len(tables))
    assert nodes <= 95 and depth <= 32 and terms <= 64


def value(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    return ARITHMETIC[op](value(a, rows), value(b, rows))


def exhaustive(tables, edges, group, expr):
    scores = {}
    for rows in product(*tables):
        for i, (p, a, op, b) in enumerate(edges, 1):
            if op != "*" and not COMPARE[op](rows[p][a], rows[i][b]):
                break
        else:
            scores.setdefault(rows[0][group], []).append(value(expr, rows))
    return tuple((k, len(v), sum(v)) for k, v in sorted(scores.items()))


def main():
    inputs = tuple(cases())
    assert inputs == tuple(cases()) and len(inputs) == 8
    names = set()
    operators = set()
    for case in inputs:
        assert type(case) is tuple and len(case) == 5
        name, tables, edges, group, expr = case
        assert type(name) is str and name.isascii() and name.isalpha()
        assert name.islower() and len(name) <= 16 and name not in names
        names.add(name)
        validate(tables, edges, group, expr)
        operators.update(edge[2] for edge in edges)
        actual = exhaustive(tables, edges, group, expr)
        assert actual == EXPECTED[name], (name, actual, EXPECTED[name])
        reversed_tables = tuple(table[::-1] for table in tables)
        assert exhaustive(reversed_tables, edges, group, expr) == actual
    assert names == EXPECTED.keys() and operators == COMPARE.keys()
    print("All eight cases matched their hand results in both row orders.")


if __name__ == "__main__":
    main()
