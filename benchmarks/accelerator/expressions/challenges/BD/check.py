"""Validate the eight fixtures and compare direct enumeration with hand totals."""

import operator
import os
import sys
from itertools import product
from math import prod

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import cases


TESTS = {"==": operator.eq, "!=": operator.ne, "<": operator.lt, ">": operator.gt,
         "<=": operator.le, ">=": operator.ge, "*": lambda a, b: True}
OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul}


# Hand totals from algebraic identities or the few allowed key combinations.
LOW = -(2**32 + 1)
EXPECTED = {
    # (x-u)(y-v)
    "crossed": ((-1, 6, -22), (4, 2, 0)),
    # qxy(x-y+q)
    "powers": ((-2, 2, -16), (3, 2, 48)),
    # xy-uv+(k-1)(xv-yu)
    "siblings": ((-3, 2, 14), (5, 10, -104)),
    # With t=k the two products reduce to 2(x-a)kv. Add az separately.
    "nested": ((0, 9, 195), (2, 5, 31)),
    "degree": ((0, 1, LOW), (1, 3, LOW + 2 * (3**32 - 2) * 2**15)),
    # For key 0 the third factor sums to zero. For key 1 each table
    # offers two rows at its forced key, so multiply their six local sums.
    "lattice": ((0, 64, 0), (1, 64, -4 * 4 * 10 * 8 * 14 * 14)),
    # Summing both free components gives -45x+11y for each root-child pair.
    "islands": ((-1, 27, -382), (2, 18, 158)),
    "vanish": ((-1, 4, 0), (1, 6, 0)),
}
TERM_COUNTS = {"crossed": 4, "powers": 3, "siblings": 6, "nested": 9,
               "degree": 2, "lattice": 64, "islands": 6, "vanish": 16}


def field(x):
    return type(x) is int and 0 <= x < 4


def inspect(expr, n, depth=1):
    # Count syntactic occurrences, including both operands of a shared square.
    assert depth <= 32
    if type(expr) is int:
        assert -1_000_000 <= expr <= 1_000_000
        return 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, left, right = expr
    assert type(op) is str
    if op == "col":
        assert type(left) is int and 0 <= left < n and field(right)
        return 1, 1
    assert op in OPS
    a, u = inspect(left, n, depth + 1)
    b, v = inspect(right, n, depth + 1)
    return a + b + 1, u * v if op == "*" else u + v


def validate(case):
    assert type(case) is tuple and len(case) == 5
    label, tables, edges, group, expr = case
    assert type(label) is str and 1 <= len(label) <= 12
    assert label.isascii() and label.isalpha() and label.islower()
    assert type(tables) is tuple and 1 <= len(tables) <= 8
    for table in tables:
        assert type(table) is tuple and len(table) <= 16384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    assert prod(max(1, len(table)) for table in tables) <= 4096
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for i, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        parent, a, op, b = edge
        assert type(parent) is int and 0 <= parent < i
        assert field(a) and field(b)
        assert type(op) is str and op in TESTS
    assert field(group)
    nodes, terms = inspect(expr, len(tables))
    assert nodes <= 95 and terms == TERM_COUNTS[label] <= 64
    if label == "degree":
        assert nodes == 95


def value(expr, rows):
    if type(expr) is int:
        return expr
    op, x, y = expr
    if op == "col":
        return rows[x][y]
    return OPS[op](value(x, rows), value(y, rows))


def brute(tables, edges, group, expr):
    answers = {}
    for rows in product(*tables):
        if all(TESTS[op](rows[p][a], rows[i][b])
               for i, (p, a, op, b) in enumerate(edges, 1)):
            key = rows[0][group]
            answers.setdefault(key, []).append(value(expr, rows))
    return tuple((k, len(v), sum(v)) for k, v in sorted(answers.items()))


if __name__ == "__main__":
    batch = tuple(cases())
    assert len(batch) == 8 and batch == tuple(cases())
    seen, operators = set(), set()
    for case in batch:
        validate(case)
        label, tables, edges, group, expr = case
        assert label not in seen
        seen.add(label)
        operators.update(e[2] for e in edges)
        actual = brute(tables, edges, group, expr)
        assert all(type(row) is tuple and len(row) == 3 and row[1] > 0
                   and all(type(v) is int for v in row) for row in actual)
        assert actual == EXPECTED[label], (label, actual, EXPECTED[label])
    assert seen == set(EXPECTED) and operators == set(TESTS)
    print("Eight deterministic cases passed all bounds and exact grouped totals")
