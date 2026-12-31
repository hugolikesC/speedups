"""Check every surviving root position as well as every grouped answer."""

import re
import sys
from itertools import product
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def reference(tables, edges, group):
    counts = {}
    totals = {}
    live = set()
    for index, root in enumerate(tables[0]):
        label = root[group]
        for others in product(*tables[1:]):
            rows = (root,) + others
            if all(rows[p][a] == rows[i][b] for i, (p, a, b) in enumerate(edges, 1)):
                live.add(index)
                counts[label] = counts.get(label, 0) + 1
                totals[label] = totals.get(label, 0) + prod(row[0] for row in rows)
    rejected = {r[group] for i, r in enumerate(tables[0]) if i not in live}
    assert rejected.intersection(counts), "each case needs a partially matching label"
    answer = tuple((k, counts[k], totals[k]) for k in sorted(counts))
    return tuple(sorted(live)), answer


def validate(tables, edges, group):
    assert type(tables) is tuple and 1 <= len(tables) <= 12
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    assert type(group) is int and 1 <= group <= 3
    choices = bound = 1
    for table in tables:
        assert type(table) is tuple and len(table) <= 32
        weight = 1
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -(2**31) <= v < 2**31 for v in row)
            weight = max(weight, abs(row[0]))
        choices *= max(1, len(table))
        bound *= max(1, len(table)) * weight
    assert choices <= 20000 and bound <= 2**55
    for i, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(x) is int for x in edge)
        p, a, b = edge
        assert 0 <= p < i and 1 <= a <= 3 and 1 <= b <= 3


def check():
    lo, hi = -2147483648, 2147483647
    expected = {
        "miss_first": ((1,), ((4, 1, 15),)),
        "miss_last": ((0,), ((4, 1, 15),)),
        "split_witnesses": ((3,), ((2, 1, -102),)),
        "last_link": ((1,), ((-8, 1, 15),)),
        "zero_survivor": ((1, 3), ((-6, 2, 24), (0, 2, 0))),
        "duplicate_cancellation": ((0, 1, 4, 5), ((lo, 8, 0), (hi, 3, 12))),
        "shared_column": ((1, 3), ((-3, 1, -24), (5, 4, 0))),
        "interleaved_labels": (
            (9, 14, 16, 25),
            ((-2, 1, hi * 65536), (-1, 3, lo * -65533), (0, 1, 0)),
        ),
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
        result = reference(tables, edges, group)
        assert result == expected[label], (label, result, expected[label])
    assert seen == set(expected)


if __name__ == "__main__":
    check()
    print("All eight cases passed exhaustive row and group checks.")
