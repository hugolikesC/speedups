"""Validate and exhaustively evaluate the eight small chain fixtures."""

from itertools import product
from math import prod
import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


COMPARE = {"<": operator.lt, "<=": operator.le, ">": operator.gt,
           ">=": operator.ge, "==": operator.eq, "!=": operator.ne,
           "*": lambda left, right: True}
COMBINE = {"+": operator.add, "-": operator.sub, "*": operator.mul}

# Counts and sums worked out independently from the chain boundaries.
EXPECTED = {
    "stairs": ((-6, 38, -114), (4, 12, -36)),
    # The live middle rows contribute 8, 11 and 3 at the largest threshold.
    "pivot": ((-2, 24, 8 + 11 + 3), (4, 28, 27)),
    "zigzag": ((-5, 8, -41), (8, 11, 50)),
    "deadend": (),
    "bounds": ((-4, 7, -12 * 10**24), (2, 2, 2 * 10**24)),
    "balance": ((-2, 6, 12), (3, 10, 0)),
    "holes": ((-2, 20, 48), (-1, 13, 26), (0, 6, 9)),
    # There are 34 and 21 binary paths. Four doubled levels give 16 copies.
    "ladder": ((-1, 34 * 16, -681 * 16), (1, 21 * 16, 574 * 16)),
}


def number(x, low=-1_000_000, high=1_000_000):
    return type(x) is int and low <= x <= high


def inspect(expr, n):
    if type(expr) is int:
        assert number(expr)
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, x, y = expr
    assert type(op) is str
    if op == "col":
        assert number(x, 0, n - 1) and number(y, 0, 3)
        return 1, 1, 1
    assert op in COMBINE
    a, h, m = inspect(x, n)
    b, k, r = inspect(y, n)
    return a + b + 1, max(h, k) + 1, m * r if op == "*" else m + r


def validate(case):
    assert type(case) is tuple and len(case) == 5
    label, tables, edges, group, expr = case
    assert type(label) is str and 1 <= len(label) <= 12
    assert label.isascii() and label.isalpha() and label.islower()
    assert type(tables) is tuple and 3 <= len(tables) <= 8
    for table in tables:
        assert type(table) is tuple and 0 <= len(table) <= 16384
        for row in table:
            assert type(row) is tuple and len(row) == 4 and all(map(number, row))
    assert prod(max(1, len(table)) for table in tables) <= 4096
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for i, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert number(p, 0, i - 1) and p == i - 1
        assert number(a, 0, 3) and number(b, 0, 3)
        assert type(op) is str and op in COMPARE
    assert sum(op in ("<", "<=", ">", ">=") for _, _, op, _ in edges) >= 2
    assert number(group, 0, 3)
    nodes, depth, terms = inspect(expr, len(tables))
    assert nodes <= 95 and depth <= 32 and terms <= 64


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, left, right = expr
    if op == "col":
        return rows[left][right]
    return COMBINE[op](evaluate(left, rows), evaluate(right, rows))


def exhaustive(tables, edges, group, expr):
    totals = {}
    for rows in product(*tables):
        if all(COMPARE[op](rows[p][a], rows[i][b])
               for i, (p, a, op, b) in enumerate(edges, 1)):
            label = rows[0][group]
            count, total = totals.get(label, (0, 0))
            totals[label] = count + 1, total + evaluate(expr, rows)
    return tuple((k, *totals[k]) for k in sorted(totals))


def sensitivity(label, tables, edges, group, expr):
    # Each ordered comparison must expose both a direction error and a
    # tie error. For exclusion, try ignoring the filter and inverting it.
    changes = {"<": ("<=", ">"), "<=": ("<", ">="),
               ">": (">=", "<"), ">=": (">", "<="), "!=": ("*", "==")}
    for j, (p, a, op, b) in enumerate(edges):
        for other in changes[op]:
            altered = edges[:j] + ((p, a, other, b),) + edges[j + 1:]
            result = exhaustive(tables, altered, group, expr)
            assert result != EXPECTED[label], (label, j, op, other)


def main():
    items = tuple(cases())
    assert len(items) == 8 and items == tuple(cases())
    seen = set()
    for item in items:
        validate(item)
        label, tables, edges, group, expr = item
        assert label in EXPECTED and label not in seen
        seen.add(label)
        result = exhaustive(tables, edges, group, expr)
        assert all(type(x) is int for triple in result for x in triple)
        assert result == EXPECTED[label], (label, result, EXPECTED[label])
        sensitivity(*item)
        if label == "deadend":
            # Dropping either endpoint restores at least one complete path.
            assert exhaustive(tables[:-1], edges[:-1], 0, 1)
            suffix = tuple((p - 1, a, op, b) for p, a, op, b in edges[1:])
            assert exhaustive(tables[1:], suffix, 0, 1)
    assert seen == set(EXPECTED)
    print("All eight threshold chains matched their expected counts and signed totals.")


if __name__ == "__main__":
    main()
