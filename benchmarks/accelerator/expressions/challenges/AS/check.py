"""Validate every case and compare literal enumeration with hand totals."""

import os
import sys
from itertools import combinations, product
from math import prod
from operator import add, eq, ge, gt, le, lt, mul, ne, sub

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import cases


PREDICATES = {"==": eq, "<": lt, "<=": le, ">": gt, ">=": ge, "!=": ne, "*": None}
ARITHMETIC = {"+": add, "-": sub, "*": mul}
HUGE = 2 * 10**288
EXPECTED = {
    "paired": ((-8, 4, 60), (0, 4, 0), (8, 4, -60)),
    "parity": ((-1, 4, -4), (1, 8, 8)),
    "square": ((-1, 4, 19), (0, 1, 0), (5, 4, 21)),
    # Determinants -1, 1, 0, 2 give sixth powers summing to 66.
    "minor": ((-2, 4, 198), (11, 8, -66)),
    "exponent": ((11, 3, -1), (22, 3, HUGE), (33, 6, HUGE - 1)),
    # Group 9 contributes 15 and -12 from its two rows.
    "fork": ((4, 1, 4), (9, 24, 3)),
    # Before root weighting the three matched middle rows give moment
    # pairs (24, -2), (24, 10) and (-16, -10). The second weight is -2b.
    "bridge": ((-7, 2, -24), (5, 6, 36), (9, 2, 0)),
    # The five nonroot pair sums multiply to -23040.
    "tensor": ((-8, 2048, 46080), (8, 2048, -92160)),
}


def dimensions(expr, n):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, x, y = expr
    assert type(op) is str
    if op == "col":
        assert type(x) is type(y) is int and 0 <= x < n and 0 <= y < 4
        return 1, 1, 1
    assert op in ARITHMETIC
    nx, dx, tx = dimensions(x, n)
    ny, dy, ty = dimensions(y, n)
    return 1 + nx + ny, 1 + max(dx, dy), tx * ty if op == "*" else tx + ty


def validate(case):
    assert type(case) is tuple and len(case) == 5
    name, tables, edges, group, expr = case
    assert type(name) is str and name.isascii() and name.isalpha() and name.islower()
    assert 1 <= len(name) <= 12
    assert type(tables) is tuple and 1 <= len(tables) <= 8
    for table in tables:
        assert type(table) is tuple and 0 <= len(table) <= 16384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    assert prod(max(1, len(table)) for table in tables) <= 4096
    assert type(group) is int and 0 <= group < 4
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert type(p) is type(a) is type(b) is int
        assert 0 <= p < child and 0 <= a < 4 and 0 <= b < 4
        assert type(op) is str and op in PREDICATES
    nodes, depth, terms = dimensions(expr, len(tables))
    assert nodes <= 95 and depth <= 32 and terms <= 64
    if name == "minor":
        assert terms == 64
    if name == "exponent":
        assert nodes == 95 and depth == 32


def evaluate(expr, selection):
    if type(expr) is int:
        return expr
    op, x, y = expr
    if op == "col":
        return selection[x][y]
    return ARITHMETIC[op](evaluate(x, selection), evaluate(y, selection))


def enumerate_case(tables, edges, group, expr):
    answers = {}
    for selection in product(*tables):
        for i, (p, a, op, b) in enumerate(edges, 1):
            test = PREDICATES[op]
            if test is not None and not test(selection[p][a], selection[i][b]):
                break
        else:
            key = selection[0][group]
            count, total = answers.get(key, (0, 0))
            answers[key] = count + 1, total + evaluate(expr, selection)
    return tuple((k, *answers[k]) for k in sorted(answers))


def confirm_correlations(name, tables):
    if name == "paired":
        for k in (0, 3):
            projections = [sorted(r[k] for r in tables[0] if r[2] == g)
                           for g in (-8, 0, 8)]
            assert projections[0] == projections[1] == projections[2]
    if name == "parity":
        for a, b in combinations((1, 2, 3), 2):
            for sign in (-1, 1):
                pairs = sorted((r[a], r[b]) for r in tables[1] if r[0] == sign)
                assert pairs == list(product((-1, 1), repeat=2))
    if name == "tensor":
        assert prod(map(len, tables)) == 4096
        for table in tables:
            assert all(sum(column) == 0 for column in zip(*table))


if __name__ == "__main__":
    batch = tuple(cases())
    assert len(batch) == 8 and batch == tuple(cases())
    for case in batch:
        validate(case)
    assert {case[0] for case in batch} == set(EXPECTED)
    assert {edge[2] for case in batch for edge in case[2]} == set(PREDICATES)
    for name, tables, edges, group, expr in batch:
        confirm_correlations(name, tables)
        result = enumerate_case(tables, edges, group, expr)
        assert result == EXPECTED[name], (name, result, EXPECTED[name])
    print("Passed all eight cases, all seven edge operators and the marginal checks.")
