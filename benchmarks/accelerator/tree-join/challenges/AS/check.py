"""Check the input contract and all eight hand results by enumeration."""

import os
import re
import sys
from itertools import product
from math import prod

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import cases


def reference(tables, edges, group):
    contributions = {}
    for rows in product(*tables):
        if all(rows[p][a] == rows[i][b] for i, (p, a, b) in enumerate(edges, 1)):
            label = rows[0][group]
            contributions.setdefault(label, []).append(prod(row[0] for row in rows))
    return tuple(
        (label, len(terms), sum(terms)) for label, terms in sorted(contributions.items())
    )


def validate(case):
    assert type(case) is tuple and len(case) == 4
    name, tables, edges, group = case
    assert type(name) is str and re.fullmatch(r"[a-z][a-z0-9_]{1,45}", name)
    assert type(tables) is tuple and 1 <= len(tables) <= 2
    assert type(group) is int and 1 <= group <= 3
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(k) is int for k in edge)
        p, a, b = edge
        assert 0 <= p < child and 1 <= a <= 3 and 1 <= b <= 3

    size = bound = 1
    for table in tables:
        assert type(table) is tuple and len(table) <= 32
        magnitude = 1
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(k) is int and -(2**31) <= k < 2**31 for k in row)
            magnitude = max(magnitude, abs(row[0]))
        size *= max(1, len(table))
        bound *= max(1, len(table)) * magnitude
    assert size <= 20_000 and bound <= 2**55
    if name == "at_bound":
        assert bound == 2**55


def check():
    expected = {
        "empty_root": (),
        "zero_only": ((-2147483648, 1, 0),),
        "solo_bag": (
            (-2147483648, 2, 0), (-1, 2, 0),
            (0, 2, -4294967296), (2147483647, 2, 4294967294),
        ),
        "many_first": ((-4, 5, 18), (7, 1, 0), (9, 3, -8)),
        "few_first": ((-7, 3, -3), (40, 6, 13)),
        "at_bound": ((2147483647, 4, -36_028_792_715_608_065),),
        "false_cross": (),
        "self_join": ((-3, 4, -24), (5, 2, 0), (7, 2, 10)),
    }
    batch = tuple(cases())
    assert len(batch) == 8 and batch == tuple(cases())
    inputs = {}
    for case in batch:
        validate(case)
        name, tables, edges, group = case
        assert name not in inputs
        inputs[name] = tables, edges, group
        got = reference(tables, edges, group)
        assert got == expected[name], (name, got, expected[name])
    assert inputs.keys() == expected.keys()

    tables, ((_, a, b),), group = inputs["many_first"]
    assert inputs["few_first"] == (tables[::-1], ((0, b, a),), group)
    for name in ("many_first", "few_first"):
        assert sum(row[1] for row in expected[name]) == 9
        assert sum(row[2] for row in expected[name]) == 10
    exact = expected["at_bound"][0][2]
    assert int(float(exact)) != exact
    tables, ((_, a, b),), group = inputs["false_cross"]
    assert reference(tables, ((0, b, a),), group) == (
        (-2147483648, 1, 2), (2147483647, 1, 8)
    )


if __name__ == "__main__":
    check()
    print("All eight cases match their hand results")
