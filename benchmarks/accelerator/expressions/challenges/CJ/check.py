"""Validate every fixture and enumerate its physical row selections directly."""

from itertools import product
from math import prod
from operator import add, mul, sub
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


# Hand calculations use the root labels and the known multiplicities.
M = 1_000_000
EXPECTED = {
    "copies": ((-2, 12, -84), (0, 12, -84), (4, 36, -252)),
    "paired": ((-3, 8, 64), (0, 4, 4), (5, 8, -72)),
    "tail": ((-1, 24, -42), (7, 72, -126)),
    # Two independent draws of four values with sum 0 and square sum 18.
    "twins": ((-1, 16, -144), (2, 32, 576)),
    # Each root value r contributes 5 * (36*r*r - 24).
    "signed": ((-4, 90, 0), (0, 30, -120), (4, 60, 1200)),
    "empty": (),
    # The three independent subtotals for a root value r are 12*r+26, 10, 60.
    "wide": ((-M, 1024, -13200), (0, 1024, 22800), (M, 2048, 38400)),
    "powers": ((-1, 3, M**48), (0, 6, 0), (2, 6, -2 * M**48)),
}
OPS = {"+": add, "-": sub, "*": mul}


def index(value, limit):
    assert type(value) is int and 0 <= value < limit


def dimensions(expr, size):
    if type(expr) is int:
        assert -M <= expr <= M
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        index(a, size)
        index(b, 4)
        return 1, 1, 1
    assert op in OPS
    na, da, ta = dimensions(a, size)
    nb, db, tb = dimensions(b, size)
    return 1 + na + nb, 1 + max(da, db), ta * tb if op == "*" else ta + tb


def validate(case):
    assert type(case) is tuple and len(case) == 5
    label, tables, edges, group, expr = case
    assert type(label) is str and 1 <= len(label) <= 12
    assert all("a" <= ch <= "z" for ch in label)
    assert type(tables) is tuple and 1 <= len(tables) <= 8
    for table in tables:
        assert type(table) is tuple and len(table) <= 16384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -M <= v <= M for v in row)
    assert prod(max(1, len(table)) for table in tables) <= 4096
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for child, edge in enumerate(edges, start=1):
        assert type(edge) is tuple and len(edge) == 4
        parent, a, op, b = edge
        index(parent, child)
        index(a, 4)
        index(b, 4)
        # This assignment requires the entire product, with no filtering.
        assert type(op) is str and op == "*"
    index(group, 4)
    nodes, depth, terms = dimensions(expr, len(tables))
    assert nodes <= 95 and depth <= 32 and terms <= 64
    if label == "wide":
        assert terms == 64 and prod(map(len, tables)) == 4096
    if label == "powers":
        assert (nodes, depth, terms) == (95, 32, 1)


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, left, right = expr
    if op == "col":
        return rows[left][right]
    return OPS[op](evaluate(left, rows), evaluate(right, rows))


def enumerate_answers(tables, group, expr):
    totals = {}
    for rows in product(*tables):
        key = rows[0][group]
        count, total = totals.get(key, (0, 0))
        totals[key] = count + 1, total + evaluate(expr, rows)
    return tuple((key, *totals[key]) for key in sorted(totals))


def main():
    fixtures = tuple(cases())
    assert len(fixtures) == 8 and fixtures == tuple(cases())
    seen = set()
    selections = 0
    for case in fixtures:
        validate(case)
        label, tables, _, group, expr = case
        assert label not in seen
        seen.add(label)
        actual = enumerate_answers(tables, group, expr)
        assert actual == EXPECTED[label], (label, actual, EXPECTED[label])
        assert all(type(v) is int for row in actual for v in row)
        count = sum(row[1] for row in actual)
        assert count == prod(map(len, tables))
        selections += count
    assert seen == set(EXPECTED)
    print(f"Verified {len(seen)} cases and {selections} physical selections")


if __name__ == "__main__":
    main()
