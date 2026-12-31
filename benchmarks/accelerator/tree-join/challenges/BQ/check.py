"""Validate the eight inputs before enumerating their Cartesian products."""

import re
import sys
from itertools import product
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def validate(case):
    assert type(case) is tuple and len(case) == 4
    label, tables, edges, group = case
    assert type(label) is str and re.fullmatch(r"[a-z][a-z0-9_]{1,45}", label)
    assert type(tables) is tuple and 1 <= len(tables) <= 12
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    assert type(group) is int and 1 <= group <= 3
    for c, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(x) is int for x in edge)
        p, a, b = edge
        assert 0 <= p < c and 1 <= a <= 3 and 1 <= b <= 3
    choices = bound = 1
    for table in tables:
        assert type(table) is tuple and len(table) <= 32
        largest = 1
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -(2**31) <= x < 2**31 for x in row)
            largest = max(largest, abs(row[0]))
        choices *= max(1, len(table))
        bound *= max(1, len(table)) * largest
    assert choices <= 20_000 and bound <= 2**55


def exhaustive(tables, edges, group):
    totals = {}
    for rows in product(*tables):
        if all(rows[p][a] == rows[c][b] for c, (p, a, b) in enumerate(edges, 1)):
            key = rows[0][group]
            n, value = totals.get(key, (0, 0))
            totals[key] = n + 1, value + prod(row[0] for row in rows)
    return tuple((key, *totals[key]) for key in sorted(totals))


def check():
    lo, hi = -(2**31), 2**31 - 1
    expected = {
        "split_pair": (),
        "swapped_pair": ((7, 1, -30),),
        "pairwise_only": (),
        "zero_weight_groups": ((-5, 8, 0), (8, 2, 0)),
        "buried_split": ((2, 2, -240),),
        "split_after_filtering": ((-1, 1, 90),),
        "skewed_multiplicity": ((lo, 3616, 50640 * lo), (hi, 480, -7440 * lo)),
        "shared_key_limits": ((7, 1, 120),),
    }
    batches = tuple(cases())
    assert len(batches) == 8 and batches == tuple(cases())
    by_name = {}
    for case in batches:
        validate(case)
        label, tables, edges, group = case
        assert label not in by_name
        by_name[label] = tables, edges, group
        result = exhaustive(tables, edges, group)
        assert result == expected[label], (label, result)
    assert by_name.keys() == expected.keys()

    # The swap changes only how columns line up within root rows.
    a, edges, group = by_name["split_pair"]
    b, other_edges, other_group = by_name["swapped_pair"]
    assert (a[1:], edges, group) == (b[1:], other_edges, other_group)
    for x, y in zip(zip(*a[0]), zip(*b[0])):
        assert sorted(x) == sorted(y)

    # Each pair of children can match together but the triple cannot.
    tables, edges, _ = by_name["pairwise_only"]
    for omitted in range(1, 4):
        reduced = tables[:omitted] + tables[omitted + 1:]
        links = edges[:omitted - 1] + edges[omitted:]
        matches = exhaustive(reduced, links, 1)
        assert sum(count for _, count, _ in matches) == 1


if __name__ == "__main__":
    check()
    print("All eight exhaustive results and structural checks passed.")
