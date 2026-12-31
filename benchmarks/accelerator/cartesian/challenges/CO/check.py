"""Check all eight formulas by enumeration and independent identities."""

from itertools import product
from math import prod
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def bounded(value):
    return type(value) is int and -1_000_000 <= value <= 1_000_000


def inspect(expr, sources):
    if type(expr) is int:
        assert bounded(expr)
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < sources
        assert type(b) is int and 0 <= b < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    n1, d1, t1 = inspect(a, sources)
    n2, d2, t2 = inspect(b, sources)
    return 1 + n1 + n2, 1 + max(d1, d2), t1 * t2 if op == "*" else t1 + t2


def value(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    left, right = value(a, rows), value(b, rows)
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    return left * right


def main():
    expected = {
        "offset_first": -5,
        "offset_last": 5,
        "negative_square": -2 * (49 + 1 + 49),
        "paired_fields": (0 - 3 + 35) * -2,
        "nested_subtraction": 6 * 12 - (-6) * 8 + (-7) * 6,
        "surviving_bias": -36,
        "shifted_cube": -6 * 10**24 - 2,
        "eight_sources": -(1**4 * 5**4),
    }
    family = tuple(cases())
    assert len(family) == 8 and family == tuple(cases())
    seen = {}
    for case in family:
        assert type(case) is tuple and len(case) == 3
        label, tables, expr = case
        assert type(label) is str and re.fullmatch("[a-z][a-z_]{1,30}", label)
        assert label not in seen
        seen[label] = tables, expr
        assert type(tables) is tuple and 1 <= len(tables) <= 8
        for table in tables:
            assert type(table) is tuple and len(table) <= 65_536
            for row in table:
                assert type(row) is tuple and len(row) == 4 and all(map(bounded, row))
        choices = prod(max(1, len(table)) for table in tables)
        assert choices <= 4096
        nodes, depth, terms = inspect(expr, len(tables))
        assert nodes <= 127 and depth <= 32 and terms <= 256
        if label == "eight_sources":
            assert (choices, terms) == (4096, 256)
        actual = sum(value(expr, rows) for rows in product(*tables))
        assert actual == expected[label], (label, actual, expected[label])
    assert seen.keys() == expected.keys()
    tables, first = seen["offset_first"]
    others, last = seen["offset_last"]
    assert tables == others
    for rows in product(*tables):
        assert value(first, rows) == -value(last, rows)
    tables, expr = seen["surviving_bias"]
    for rows in product(*tables):
        assert value(expr, rows) == 1 - 2 * rows[2][3]
    print("All eight affine cases passed")


if __name__ == "__main__":
    main()
