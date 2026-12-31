"""Check the generator contract and hand-derived results by enumeration."""

from itertools import product
from math import prod
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def reference(tables, edges, group):
    buckets = {}
    for chosen in product(*tables):
        if all(chosen[p][a] == chosen[c][b]
               for c, (p, a, b) in enumerate(edges, 1)):
            k = chosen[0][group]
            count, total = buckets.get(k, (0, 0))
            buckets[k] = (count + 1, total + prod(row[0] for row in chosen))
    return tuple((k, *buckets[k]) for k in sorted(buckets))


def validate(tables, edges, group):
    assert type(tables) is tuple and 1 <= len(tables) <= 12
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    assert type(group) is int and 1 <= group <= 3
    for c, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(x) is int for x in edge)
        p, a, b = edge
        assert 0 <= p < c and 1 <= a <= 3 and 1 <= b <= 3

    choices = magnitude = 1
    for table in tables:
        assert type(table) is tuple and len(table) <= 32
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -(2**31) <= x < 2**31 for x in row)
        size = max(1, len(table))
        weight = max((abs(row[0]) for row in table), default=1)
        choices *= size
        magnitude *= size * max(1, weight)
    assert choices <= 20_000
    assert magnitude <= 2**55


def check():
    low, high = -(2**31), 2**31 - 1
    expected = {
        "zero_parent": ((-9, 6, 0), (6, 1, -12)),
        "zero_bridge": ((-1, 4, 0), (0, 2, -12)),
        "mixed_siblings": ((0, 6, -12), (1, 2, 0)),
        "premature_cancellation": ((-7, 3, -5), (1, 2, 0), (3, 1, 2)),
        "wide_remainder": ((-5, 3, -67_108_865),),
        "odd_negative": ((low, 2, -high * 8_388_607),),
        "shared_group_key": ((low, 8, -24), (high, 2, 0)),
        "deep_fanout": ((-1, 8192, 0), (0, 4096, 0), (3, 4096, -4096)),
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
        answer = reference(tables, edges, group)
        assert answer == expected[label], (label, answer, expected[label])
    assert seen == set(expected)
    print("All eight cases passed bounds and exhaustive checks.")


if __name__ == "__main__":
    check()
