"""Validate every fixture and compare hand results with exhaustive joins."""

import re
import sys
from itertools import product
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def validate(tables, edges, group):
    assert type(tables) is tuple and 1 <= len(tables) <= 12
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    assert type(group) is int and 1 <= group <= 3
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(x) is int for x in edge)
        parent, a, b = edge
        assert 0 <= parent < child and 1 <= a <= 3 and 1 <= b <= 3
    choices = bound = 1
    for table in tables:
        assert type(table) is tuple and len(table) <= 32
        largest = 1
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -(2**31) <= x < 2**31 for x in row)
            largest = max(largest, abs(row[0]))
        size = max(1, len(table))
        choices *= size
        bound *= size * largest
    assert choices <= 20_000 and bound <= 2**55


def exhaustive(tables, edges, group):
    matches = {}
    for selected in product(*tables):
        for child, (parent, a, b) in enumerate(edges, 1):
            if selected[parent][a] != selected[child][b]:
                break
        else:
            label = selected[0][group]
            matches.setdefault(label, []).append(prod(row[0] for row in selected))
    return tuple((k, len(v), sum(v)) for k, v in sorted(matches.items()))


def main():
    expected = {
        "empty_root": (),
        "gap_in_root": ((-8, 1, 10), (8, 1, 12)),
        "siblings_without_root": (),
        "unrelated_column": ((-7, 3, -3), (12, 2, 0)),
        "hidden_chain_keys": ((5, 2, 12), (9, 1, 8)),
        "separate_branch_keys": ((20, 1, 48), (22, 1, 0)),
        "missing_fanout_key": ((4, 1, 120), (8, 1, 4)),
        "admitted_fanout_key": ((-5, 3375, -20250), (4, 1, 120), (8, 1, 4)),
    }
    batch = tuple(cases())
    assert len(batch) == 8 and batch == tuple(cases())
    seen = set()
    for entry in batch:
        assert type(entry) is tuple and len(entry) == 4
        label, tables, edges, group = entry
        assert type(label) is str and re.fullmatch(r"[a-z][a-z0-9_]{1,45}", label)
        assert label not in seen
        seen.add(label)
        validate(tables, edges, group)
        actual = exhaustive(tables, edges, group)
        assert actual == expected[label], (label, actual)
    assert seen == set(expected)
    print("All eight cases passed bounds and exhaustive checks")


if __name__ == "__main__":
    main()
