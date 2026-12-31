"""Validate the eight inputs and compare exhaustive results with fixed answers."""

from itertools import product
from math import prod
from operator import add, eq, ge, gt, le, lt, mul, ne, sub
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


TEST = {"==": eq, "!=": ne, "<": lt, "<=": le, ">": gt, ">=": ge,
        "*": lambda a, b: True}
OPS = {"+": add, "-": sub, "*": mul}
EXPECTED = {
    "empty": (),
    "zero": ((0, 1, 0),),
    "negative": ((-2, 1024, -1_024_000_000), (-1, 3072, -3_072_000_000)),
    "tower": ((-5, 1, -(10**288)), (4, 2, -2 * 10**288)),
    "bare": ((-1_000_000, 2, 0), (0, 1, -4), (1_000_000, 3, -4)),
    "pairing": ((-4, 2, 0), (5, 2, 32)),
    "identity": ((-8, 3, 0), (1, 1, 0)),
    # Thresholds 1, 2, 3 and 7 admit 1, 7, 9 and 10 child-leaf pairs.
    # Each pair admits three independent choices and earns 15 per selection.
    "branches": ((-5, 27, 405), (10, 30, 450), (80, 24, 360)),
}


def index(i, size):
    return type(i) is int and 0 <= i < size


def number(x):
    return type(x) is int and -1_000_000 <= x <= 1_000_000


def shape(expr, size):
    if type(expr) is int:
        assert number(expr)
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, left, right = expr
    assert type(op) is str
    if op == "col":
        assert index(left, size) and index(right, 4)
        return 1, 1, 1
    assert op in OPS
    n, h, x = shape(left, size)
    m, d, y = shape(right, size)
    return n + m + 1, max(h, d) + 1, x * y if op == "*" else x + y


def validate(case):
    assert type(case) is tuple and len(case) == 5
    label, tables, edges, group, expr = case
    assert type(label) is str and 1 <= len(label) <= 12
    assert label.isascii() and label.isalpha() and label.islower()
    assert type(tables) is tuple and 1 <= len(tables) <= 8
    for table in tables:
        assert type(table) is tuple and len(table) <= 16384
        for row in table:
            assert type(row) is tuple and len(row) == 4 and all(map(number, row))
    assert prod(max(1, len(t)) for t in tables) <= 4096
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        parent, a, op, b = edge
        assert index(parent, child) and index(a, 4) and index(b, 4)
        assert type(op) is str and op in TEST
    assert index(group, 4)
    nodes, depth, terms = shape(expr, len(tables))
    assert nodes <= 95 and depth <= 32 and terms <= 64
    if label == "tower":
        assert (nodes, depth, terms) == (95, 32, 1)
    if label == "identity":
        assert terms == 64


def value(expr, selected):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return selected[a][b]
    return OPS[op](value(a, selected), value(b, selected))


def exhaustive(tables, edges, group, expr):
    values = {}
    for rows in product(*tables):
        if all(TEST[op](rows[parent][a], rows[i][b])
               for i, (parent, a, op, b) in enumerate(edges, 1)):
            key = rows[0][group]
            values.setdefault(key, []).append(value(expr, rows))
    return tuple((k, len(v), sum(v)) for k, v in sorted(values.items()))


def main():
    batch = tuple(cases())
    assert len(batch) == 8 and batch == tuple(cases())
    seen = set()
    for case in batch:
        validate(case)
        label = case[0]
        assert label in EXPECTED and label not in seen
        seen.add(label)
        result = exhaustive(*case[1:])
        assert result == EXPECTED[label], (label, result, EXPECTED[label])
        assert all(count > 0 and all(type(x) is int for x in (key, count, total))
                   for key, count, total in result)
    assert seen == set(EXPECTED)
    print("All eight deterministic cases meet the contract and the exact expected results.")


if __name__ == "__main__":
    main()
