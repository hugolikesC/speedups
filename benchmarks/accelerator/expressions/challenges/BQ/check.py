"""Check the input bounds and compare complete tiny joins with hand totals."""

import operator
import sys
from itertools import product
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


TESTS = {"==": operator.eq, "!=": operator.ne, "<": operator.lt,
         "<=": operator.le, ">": operator.gt, ">=": operator.ge,
         "*": lambda parent, child: True}
ARITH = {"+": operator.add, "-": operator.sub, "*": operator.mul}

# At the ceiling the tied child weights sum to 5. At the floor the
# three surviving extensions have zero combined value for every parent.
# In the band, the two parents in group 2 give 77 + 4 or 208 + 77.
# In the flat case the signed total is (1 * 8 - 3 * 5) * (3 - 1) - 18.
EXPECTED = {
    "ceilinglt": ((-5, 3, -10), (0, 4, 11)),
    "ceilingle": ((-5, 4, -22), (0, 5, 9), (7, 6, 30)),
    "floorgt": ((4, 8, -20),),
    "floorge": ((-9, 3, 0), (4, 11, -12)),
    "openband": ((-1, 4, 17), (0, 16, 120), (2, 5, 81)),
    "closedband": ((-1, 16, -152), (0, 16, 120), (2, 20, 285)),
    "flatgt": (),
    "flatge": ((11, 18, -32),),
}


def number(x):
    return type(x) is int and -1_000_000 <= x <= 1_000_000


def index(x, n=4):
    return type(x) is int and 0 <= x < n


def inspect_expr(expr, size, depth=1):
    assert depth <= 32
    if number(expr):
        return 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert index(a, size) and index(b)
        return 1, 1
    assert op in ARITH
    n, t = inspect_expr(a, size, depth + 1)
    m, u = inspect_expr(b, size, depth + 1)
    return 1 + n + m, t * u if op == "*" else t + u


def validate(case):
    assert type(case) is tuple and len(case) == 5
    label, tables, edges, group, expr = case
    assert type(label) is str and label.isascii() and label.isalpha()
    assert label.islower() and len(label) <= 16
    assert type(tables) is tuple and 1 <= len(tables) <= 8
    for rows in tables:
        assert type(rows) is tuple and len(rows) <= 16384
        for row in rows:
            assert type(row) is tuple and len(row) == 4 and all(map(number, row))
    assert prod(max(1, len(rows)) for rows in tables) <= 4096
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert index(p, child) and index(a) and index(b)
        assert type(op) is str and op in TESTS
    assert index(group)
    nodes, length = inspect_expr(expr, len(tables))
    assert nodes <= 95 and length <= 64


def arithmetic(expr, selection):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return selection[a][b]
    return ARITH[op](arithmetic(a, selection), arithmetic(b, selection))


def matching(tables, edges):
    for ids in product(*(range(len(rows)) for rows in tables)):
        selection = tuple(rows[i] for rows, i in zip(tables, ids))
        if all(TESTS[op](selection[p][a], selection[c][b])
               for c, (p, a, op, b) in enumerate(edges, 1)):
            yield ids, selection


def exhaustive(tables, edges, group, expr):
    groups = {}
    for _, selection in matching(tables, edges):
        key = selection[0][group]
        groups.setdefault(key, []).append(arithmetic(expr, selection))
    return tuple((k, len(v), sum(v)) for k, v in sorted(groups.items()))


def check_pair(strict, inclusive):
    name, tables, edges, group, expr = strict
    other, same_tables, changed, same_group, same_expr = inclusive
    assert (tables, group, expr) == (same_tables, same_group, same_expr)
    assert EXPECTED[name] != EXPECTED[other]
    assert edges != changed
    admitted = tuple(matching(tables, changed))
    for c, (old, new) in enumerate(zip(edges, changed, strict=True), 1):
        if old == new:
            continue
        p, a, op, b = old
        assert op in ("<", ">") and new == (p, a, op + "=", b)
        keys = [row[b] for row in tables[c]]
        # Two different physical child rows must survive all other filters.
        ties = {min(keys): set(), max(keys): set()}
        for ids, rows in admitted:
            key = rows[c][b]
            if key in ties and rows[p][a] == key:
                ties[key].add(ids[c])
        assert any(len(ids) >= 2 for ids in ties.values())


if __name__ == "__main__":
    items = tuple(cases())
    assert len(items) == 8 and items == tuple(cases())
    for item in items:
        validate(item)
        value = exhaustive(*item[1:])
        assert value == EXPECTED[item[0]], (item[0], value)
    assert {item[0] for item in items} == set(EXPECTED)
    for i in range(0, 8, 2):
        check_pair(items[i], items[i + 1])
    print("Eight valid cases in four endpoint pairs matched every hand total.")
