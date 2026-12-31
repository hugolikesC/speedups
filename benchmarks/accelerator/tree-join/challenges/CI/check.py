"""Validate bounds and use the full Cartesian product as a tiny oracle."""

import re
import sys
from itertools import product
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def reference(tables, edges, group):
    groups = {}
    for selected in product(*tables):
        for child, (parent, a, b) in enumerate(edges, 1):
            if selected[parent][a] != selected[child][b]:
                break
        else:
            label = selected[0][group]
            count, total = groups.get(label, (0, 0))
            groups[label] = count + 1, total + prod(row[0] for row in selected)
    return tuple((key, *groups[key]) for key in sorted(groups))


def check():
    samples = tuple(cases())
    assert samples == tuple(cases()) and len(samples) == 8
    labels = set()
    for sample in samples:
        assert type(sample) is tuple and len(sample) == 4
        label, tables, edges, group = sample
        assert type(label) is str and re.fullmatch(r"[a-z][a-z0-9_]{1,45}", label)
        assert label not in labels
        labels.add(label)
        assert type(group) is int and 1 <= group <= 3
        assert type(tables) is tuple and 3 <= len(tables) <= 12
        size = bound = 1
        for table in tables:
            assert type(table) is tuple and 1 <= len(table) <= 32
            for row in table:
                assert type(row) is tuple and len(row) == 4
                assert all(type(x) is int and -(1 << 31) <= x < (1 << 31) for x in row)
            size *= len(table)
            bound *= len(table) * max(1, max(abs(row[0]) for row in table))
        assert size <= 20000 and bound <= 2**55
        assert type(edges) is tuple and len(edges) == len(tables) - 1
        for child, edge in enumerate(edges, 1):
            assert type(edge) is tuple and len(edge) == 3
            assert all(type(x) is int for x in edge)
            parent, a, b = edge
            assert parent == child - 1 and 1 <= a <= 3 and 1 <= b <= 3
            assert any(x[a] == y[b] for x in tables[parent] for y in tables[child])

        assert reference(tables, edges, group) == (), label
        # Removing either endpoint alone must restore at least one path.
        prefix = reference(tables[:-1], edges[:-1], group)
        suffix_edges = tuple((p - 1, a, b) for p, a, b in edges[1:])
        assert prefix and reference(tables[1:], suffix_edges, group), label
        if label == "split_middle":
            assert prefix == ((5, 1, 1),)
        if label == "duplicate_routes":
            assert prefix == ((9, 512, 0),)
        if label == "forced_detour":
            assert prefix == ((17, 1, 0),)
    assert {"split_middle", "duplicate_routes", "forced_detour"} <= labels


if __name__ == "__main__":
    check()
    print("All eight chains and their endpoint controls passed")
