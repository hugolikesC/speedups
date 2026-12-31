"""Check exact results and confirm that encounter order would fail each case."""

import os
import re
import sys
from itertools import product
from math import prod

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import cases


def validate(tables, edges, group):
    assert type(tables) is tuple and 1 <= len(tables) <= 12
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    assert type(group) is int and 1 <= group <= 3
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(v) is int for v in edge)
        parent, a, b = edge
        assert 0 <= parent < child and 1 <= a <= 3 and 1 <= b <= 3
    combinations = bound = 1
    for table in tables:
        assert type(table) is tuple and len(table) <= 32
        largest = 1
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -(2**31) <= v < 2**31 for v in row)
            largest = max(largest, abs(row[0]))
        combinations *= max(1, len(table))
        bound *= max(1, len(table)) * largest
    assert combinations <= 20_000 and bound <= 2**55


def enumerate_groups(tables, edges, group):
    groups = {}
    for rows in product(*tables):
        if any(rows[p][a] != rows[c][b] for c, (p, a, b) in enumerate(edges, 1)):
            continue
        label = rows[0][group]
        count, total = groups.get(label, (0, 0))
        groups[label] = count + 1, total + prod(row[0] for row in rows)
    return tuple((label, *values) for label, values in groups.items())


def check():
    late = ((-8, 2, -12), (0, 1, 3), (12, 4, -3))
    ordered = (-2147483648, -10, -2, -1, 0, 2, 10, 20, 100, 2147483647)
    expected = {
        "first_pair": ((0, 1, -3), (1, 1, 4)),
        "signed_decimal": tuple((x, 1, 1) for x in ordered),
        "zero_buckets": ((-4, 3, 0), (0, 1, 0), (7, 2, 0), (10, 1, 0)),
        "child_order": ((-1, 1, 4), (2, 2, 16), (3, 1, -3), (9, 1, 2)),
        "late_matches": late,
        "reversed_matches": late,
        "surviving_branches": ((-9, 2, 16), (-3, 2, -4), (0, 1, -3), (22, 2, -2)),
        "dense_stride": tuple((x, 1, 1) for x in range(-16, 16)),
    }
    suite = tuple(cases())
    assert len(suite) == 8 and suite == tuple(cases())
    encountered = {}
    for case in suite:
        assert type(case) is tuple and len(case) == 4
        name, tables, edges, group = case
        assert type(name) is str and re.fullmatch(r"[a-z][a-z0-9_]{1,45}", name)
        assert name not in encountered
        validate(tables, edges, group)
        result = enumerate_groups(tables, edges, group)
        assert tuple(sorted(result)) == expected[name], (name, result)
        assert result != expected[name]
        # Also reject reserving positions before testing any join predicates.
        labels = tuple(row[0] for row in expected[name])
        first = dict.fromkeys(row[group] for row in tables[0] if row[group] in labels)
        assert tuple(first) != labels
        encountered[name] = result
    assert encountered.keys() == expected.keys()
    assert encountered["late_matches"][0][0] == 12
    assert encountered["reversed_matches"][0][0] == -8


if __name__ == "__main__":
    check()
    print("All eight cases distinguish encounter order from numeric order.")
