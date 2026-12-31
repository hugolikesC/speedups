"""Validate the input limits and independently enumerate all eight joins."""

import re
import sys
from itertools import product
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def reference(tables, edges, group):
    totals = {}
    for chosen in product(*tables):
        for c, (p, a, b) in enumerate(edges, 1):
            if chosen[p][a] != chosen[c][b]:
                break
        else:
            label = chosen[0][group]
            totals.setdefault(label, []).append(prod(row[0] for row in chosen))
    return tuple((key, len(ws), sum(ws)) for key, ws in sorted(totals.items()))


def validate(case):
    assert type(case) is tuple and len(case) == 4
    label, tables, edges, group = case
    assert type(label) is str and re.fullmatch(r"[a-z][a-z0-9_]{1,45}", label)
    assert type(tables) is tuple and len(tables) == 12
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    assert type(group) is int and 1 <= group <= 3
    combinations = bound = 1
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= 32
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -(1 << 31) <= x < 1 << 31 for x in row)
        combinations *= len(table)
        bound *= len(table) * max(1, max(abs(row[0]) for row in table))
    assert combinations <= 20_000 and bound <= 2 ** 55, (label, combinations, bound)

    depth = [0]
    gaps = []
    for c, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(x) is int for x in edge)
        p, a, b = edge
        assert 0 <= p < c and 1 <= a <= 3 and 1 <= b <= 3
        depth.append(depth[p] + 1)
        if {row[a] for row in tables[p]}.isdisjoint(row[b] for row in tables[c]):
            gaps.append(c)
    assert max(depth) >= 10
    # Two empty cases have pairwise witnesses on every edge.
    assert gaps == {"last_key_absent": [11], "missing_root_link": [1]}.get(label, [])


def check():
    low, high = -(1 << 31), (1 << 31) - 1
    expected = {
        "last_key_absent": (),
        "last_key_restored": ((-91, 2 ** 11, -3 * 27 ** 11),),
        "orphan_suffix": (),
        "zero_weight_bridge": ((-41, 2, 0),),
        "sibling_row_conflict": (),
        "shared_key_survivor": ((-7, 4 * 512, -6 * 512),),
        "late_root_gate": ((low, 2048, -1024), (high, 1024, -7168)),
        "missing_root_link": (),
    }
    batch = tuple(cases())
    assert len(batch) == 8 and batch == tuple(cases())
    assert {case[0] for case in batch} == set(expected)
    for case in batch:
        validate(case)
        label, tables, edges, group = case
        result = reference(tables, edges, group)
        assert result == expected[label], (label, result, expected[label])
    print("All eight cases passed the structural, size and exhaustive checks.")


if __name__ == "__main__":
    check()
