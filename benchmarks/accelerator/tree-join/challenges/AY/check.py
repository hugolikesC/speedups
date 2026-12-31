"""Validate signed inputs, exhaustive size limits and hand-derived answers."""

import os
import re
import sys
from itertools import product
from math import prod

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import cases

LOW = -2147483648
HIGH = 2147483647


def reference(tables, edges, group):
    groups = {}
    for choice in product(*tables):
        for child, (parent, a, b) in enumerate(edges, 1):
            if choice[parent][a] != choice[child][b]:
                break
        else:
            label = choice[0][group]
            weight = prod(row[0] for row in choice)
            groups.setdefault(label, []).append(weight)
    return tuple((label, len(values), sum(values)) for label, values in sorted(groups.items()))


def validate(tables, edges, group):
    assert type(tables) is tuple and 1 <= len(tables) <= 12
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    assert type(group) is int and 1 <= group <= 3
    for c, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(x) is int for x in edge)
        p, a, b = edge
        assert 0 <= p < c and 1 <= a <= 3 and 1 <= b <= 3

    combinations = bound = 1
    for table in tables:
        assert type(table) is tuple and len(table) <= 32
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and LOW <= x <= HIGH for x in row)
        size = max(1, len(table))
        magnitude = max((abs(row[0]) for row in table), default=1)
        combinations *= size
        bound *= size * max(1, magnitude)
    assert combinations <= 20_000 and bound <= 2 ** 55
    assert {LOW, HIGH} <= {row[group] for row in tables[0]}


def check():
    expected = {
        "signed_labels": ((LOW, 1, -2), (LOW + 1, 1, 7), (-1, 1, 5),
                          (0, 1, 2), (HIGH - 1, 1, 9), (HIGH, 2, 0)),
        "sign_bit": ((LOW, 1, -7), (-1, 1, 39), (0, 1, -10), (HIGH, 1, 11)),
        "neighbors_only": (),
        "crossed_paths": ((LOW, 1, 18), (HIGH, 1, 56)),
        "zero_survives": ((LOW, 2, 0), (HIGH, 8, 0)),
        "paired_columns": ((LOW, 2, 64), (HIGH, 2, -101)),
        "equal_magnitudes": ((LOW, 2, -6442450958), (HIGH, 2, -4294967279)),
        "alternating_chain": ((LOW, 1, 96), (HIGH, 1, 128)),
    }
    batch = tuple(cases())
    assert len(batch) == 8 and batch == tuple(cases())
    seen = set()
    for case in batch:
        assert type(case) is tuple and len(case) == 4
        label, tables, edges, group = case
        assert type(label) is str and re.fullmatch(r"[a-z][a-z0-9_]{1,45}", label)
        assert label not in seen
        seen.add(label)
        validate(tables, edges, group)
        actual = reference(tables, edges, group)
        assert actual == expected[label], (label, actual)
    assert seen == set(expected)


if __name__ == "__main__":
    check()
