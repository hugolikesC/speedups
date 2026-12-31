"""Validate the bounds, projection invariants and all eight hand answers."""

from collections import Counter
from itertools import product
from math import prod
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def reference(tables, edges, group):
    counts = Counter()
    totals = Counter()
    for rows in product(*tables):
        if all(rows[parent][a] == rows[i][b]
               for i, (parent, a, b) in enumerate(edges, 1)):
            label = rows[0][group]
            counts[label] += 1
            totals[label] += prod(row[0] for row in rows)
    return tuple((label, counts[label], totals[label]) for label in sorted(counts))


def validate(case):
    assert type(case) is tuple and len(case) == 4
    label, tables, edges, group = case
    assert type(label) is str and re.fullmatch(r"[a-z][a-z0-9_]{1,45}", label)
    assert type(group) is int and group in (1, 2, 3)
    assert type(tables) is tuple and 1 <= len(tables) <= 12
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(x) is int for x in edge)
        parent, a, b = edge
        assert 0 <= parent < child and 1 <= a <= 3 and 1 <= b <= 3
    choices = bound = 1
    for table in tables:
        assert type(table) is tuple and len(table) <= 32
        weight = 1
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -(1 << 31) <= x < (1 << 31) for x in row)
            weight = max(weight, abs(row[0]))
        choices *= max(1, len(table))
        bound *= max(1, len(table)) * weight
    assert choices <= 20_000 and bound <= (1 << 55)


def main():
    low, high = -(1 << 31), (1 << 31) - 1
    expected = {
        "extra_high": ((4, 4, 3),),
        "extra_low": ((4, 5, 9),),
        "hidden_copies": ((4, 4, 3),),
        "equal_sums": ((low, 2, 4294967296), (high, 6, 4294967296)),
        "zero_or_absent": ((low, 3, 0), (0, 9, 0)),
        "shared_label": ((low, 12, 18), (high, 4, 10)),
        "diagonal": ((9, 19, 18),),
        "off_diagonal": ((9, 17, -18),),
    }
    batch = tuple(cases())
    assert len(batch) == 8 and batch == tuple(cases())
    roots = {}
    for case in batch:
        validate(case)
        label, tables, edges, group = case
        assert label not in roots
        actual = reference(tables, edges, group)
        assert actual == expected[label], (label, actual)
        roots[label] = tables[0]
    assert roots.keys() == expected.keys()

    a, b = roots["extra_high"], roots["extra_low"]
    assert set(a) == set(b) and len(a) == len(b) and Counter(a) != Counter(b)
    hidden = roots["hidden_copies"]
    assert len(set(hidden)) == len(hidden)
    assert Counter(row[:3] for row in hidden) == Counter(row[:3] for row in a)
    a, b = roots["diagonal"], roots["off_diagonal"]
    assert set(a) == set(b) and Counter(a) != Counter(b)
    for col in (1, 2):
        assert Counter(row[col] for row in a) == Counter(row[col] for row in b)
    print("All eight cases passed the bounds, projection and exhaustive checks")


if __name__ == "__main__":
    main()
