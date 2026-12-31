"""Validate the eight finite examples by direct enumeration."""

import operator
import sys
from itertools import product
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases

REL = {"==": operator.eq, "!=": operator.ne, "<": operator.lt, "<=": operator.le,
       ">": operator.gt, ">=": operator.ge, "*": lambda x, y: True}
EXPECTED = {
    "strict": ((-5, 1, -20),),
    "inclusive": ((-5, 9, 0), (3, 4, -20), (11, 4, 25)),
    "crossed": ((-7, 4, -52),),
    "complement": ((-1, 9, -63), (0, 16, -168), (1, 9, 189)),
    "interior": ((-1, 14, 52), (0, 11, 40), (1, 3, 24)),
    "branches": ((0, 6, 0), (1, 6, 6), (2, 6, 32)),
    "masked": ((-9, 12, -12 * 10**24), (4, 6, 6 * 10**24)),
    "seven": ((0, 128, 7200),),
}


def expression_shape(expr, n):
    if type(expr) is int:
        assert -1_000_000 <= expr <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is type(b) is int and 0 <= a < n and 0 <= b < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    na, da, ta = expression_shape(a, n)
    nb, db, tb = expression_shape(b, n)
    terms = ta * tb if op == "*" else ta + tb
    return na + nb + 1, 1 + max(da, db), terms


def validate(case):
    assert type(case) is tuple and len(case) == 5
    label, tables, edges, group, expr = case
    assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
    assert type(tables) is tuple and 1 <= len(tables) <= 8
    for table in tables:
        assert type(table) is tuple and len(table) <= 16384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
    assert prod(max(1, len(table)) for table in tables) <= 4096
    assert type(group) is int and 0 <= group < 4
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    directions = {}
    for i, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert type(p) is type(a) is type(b) is int
        assert 0 <= p < i and 0 <= a < 4 and 0 <= b < 4
        assert type(op) is str and op in REL
        if op[0] in "<>":
            directions.setdefault((p, a), set()).add(op[0])
    assert any(len(d) == 2 for d in directions.values())
    nodes, depth, terms = expression_shape(expr, len(tables))
    assert nodes <= 95 and depth <= 32 and terms <= 64


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, left, right = expr
    if op == "col":
        return rows[left][right]
    a, b = evaluate(left, rows), evaluate(right, rows)
    if op == "+":
        return a + b
    return a - b if op == "-" else a * b


def enumerate_choices(tables, edges, group, expr):
    groups = {}
    for rows in product(*tables):
        for i, (p, a, op, b) in enumerate(edges, 1):
            if not REL[op](rows[p][a], rows[i][b]):
                break
        else:
            key = rows[0][group]
            n, total = groups.get(key, (0, 0))
            groups[key] = n + 1, total + evaluate(expr, rows)
    return tuple((key, *groups[key]) for key in sorted(groups))


def main():
    examples = tuple(cases())
    assert len(examples) == 8 and examples == tuple(cases())
    for case in examples:
        validate(case)
    assert {case[0] for case in examples} == set(EXPECTED)
    for label, tables, edges, group, expr in examples:
        target = EXPECTED[label]
        observed = enumerate_choices(tables, edges, group, expr)
        assert observed == target, (label, observed, target)
        reversed_rows = tuple(t[::-1] for t in tables)
        assert enumerate_choices(reversed_rows, edges, group, expr) == target

        # Negative control. Reuse the first ordered comparison on each field.
        first, wrong = {}, []
        for p, a, op, b in edges:
            if op[0] in "<>":
                op = first.setdefault((p, a), op)
            wrong.append((p, a, op, b))
        assert enumerate_choices(tables, tuple(wrong), group, expr) != target, label
    print("Eight expected answers, reversals and wrong-comparator controls passed.")


if __name__ == "__main__":
    main()
