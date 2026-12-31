"""Check each case against a direct enumeration of all row choices."""

from itertools import product
from math import prod
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def reference(tables, edges, group):
    totals = {}
    for rows in product(*tables):
        if all(rows[p][a] == rows[c][b] for c, (p, a, b) in enumerate(edges, 1)):
            label = rows[0][group]
            count, total = totals.get(label, (0, 0))
            totals[label] = (count + 1, total + prod(row[0] for row in rows))
    return tuple((label, *totals[label]) for label in sorted(totals))


def check_input(tables, edges, group):
    assert type(tables) is tuple and 1 <= len(tables) <= 12
    assert type(group) is int and 1 <= group <= 3
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    size = bound = 1
    for table in tables:
        assert type(table) is tuple and len(table) <= 32
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -(1 << 31) <= v < (1 << 31) for v in row)
        length = max(1, len(table))
        size *= length
        bound *= length * max(1, max((abs(row[0]) for row in table), default=1))
    assert size <= 20_000 and bound <= 2**55

    coverage = []
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(v) is int for v in edge)
        parent, a, b = edge
        assert 0 <= parent < child and 1 <= a <= 3 and 1 <= b <= 3
        if parent == 0:
            keyset = {row[b] for row in tables[child]}
            coverage.append(all(row[a] in keyset for row in tables[0]))
    assert len(coverage) >= 2 and any(coverage)


def main():
    expected = {
        "constant_key": ((11, 6, 24),),
        "zero_multiplier": ((-2147483648, 3, 0), (2147483647, 3, 0)),
        "paired_keys": ((7, 5, 8),),
        "exchanged_keys": ((7, 9, 4),),
        "only_orphan_survives": (),
        "independent_descendants": ((4, 4, 28),),
        "shared_label": ((-2147483648, 2, -30), (2147483647, 2, 28)),
        "repeated_subtrees": ((-2, 6080, -12160), (5, 6080, -24320)),
    }
    family = tuple(cases())
    assert len(family) == 8 and family == tuple(cases())
    seen = {}
    for case in family:
        assert type(case) is tuple and len(case) == 4
        label, tables, edges, group = case
        assert type(label) is str and re.fullmatch(r"[a-z][a-z0-9_]{1,45}", label)
        assert label not in seen
        seen[label] = (tables, edges, group)
        check_input(tables, edges, group)
        answer = reference(tables, edges, group)
        assert answer == expected[label], (label, answer)
    assert seen.keys() == expected.keys()
    left, edges, group = seen["paired_keys"]
    right, other_edges, other_group = seen["exchanged_keys"]
    assert edges == other_edges and group == other_group and left[1:] == right[1:]
    assert sorted(left[0]) != sorted(right[0])
    for col in range(4):
        assert sorted(r[col] for r in left[0]) == sorted(r[col] for r in right[0])
    assert expected["paired_keys"] != expected["exchanged_keys"]
    print("All eight cases passed")


if __name__ == "__main__":
    main()
