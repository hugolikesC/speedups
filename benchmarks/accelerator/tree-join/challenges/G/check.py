"""Check the input bounds and all eight hand-derived results."""

import re
import sys
from itertools import product
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


EXPECTED = {
    "isolated_zero": ((-1, 1, 0), (0, 2, 0)),
    "broken_zero_path": (),
    "complete_zero_path": ((0, 2, 0),),
    "empty_side": (),
    "zero_or_missing": ((-5, 1, 0), (0, 3, 0), (2147483647, 1, 8)),
    "disjoint_siblings": ((0, 12, 0),),
    "cancellation_and_zero": ((-2147483648, 2, 0), (0, 1, 0), (7, 2, 24)),
    "deep_zero_fanout": ((0, 4096, 0),),
}


def exhaustive(tables, edges, group):
    counts, totals = {}, {}
    for rows in product(*tables):
        if all(rows[parent][a] == rows[child][b]
               for child, (parent, a, b) in enumerate(edges, 1)):
            label = rows[0][group]
            counts[label] = counts.get(label, 0) + 1
            totals[label] = totals.get(label, 0) + prod(row[0] for row in rows)
    return tuple((k, counts[k], totals[k]) for k in sorted(counts))


def check_bounds(tables, edges, group):
    assert type(tables) is tuple and 1 <= len(tables) <= 12
    assert type(group) is int and 1 <= group <= 3
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(i) is int for i in edge)
        parent, a, b = edge
        assert 0 <= parent < child and 1 <= a <= 3 and 1 <= b <= 3

    combinations = weight_bound = 1
    for table in tables:
        assert type(table) is tuple and len(table) <= 32
        maximum = 1
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(i) is int and -(2 ** 31) <= i < 2 ** 31 for i in row)
            maximum = max(maximum, abs(row[0]))
        combinations *= max(1, len(table))
        weight_bound *= max(1, len(table)) * maximum
    assert combinations <= 20_000 and weight_bound <= 2 ** 55


def main():
    batch = tuple(cases())
    assert len(batch) == 8 and batch == tuple(cases())
    names = set()
    for example in batch:
        assert type(example) is tuple and len(example) == 4
        label, tables, edges, group = example
        assert type(label) is str and re.fullmatch(r"[a-z][a-z0-9_]{1,45}", label)
        assert label not in names
        names.add(label)
        check_bounds(tables, edges, group)
        answer = exhaustive(tables, edges, group)
        assert answer == EXPECTED[label], (label, answer)
    assert names == set(EXPECTED)
    print("All eight inputs satisfy the bounds and match the exhaustive reference.")


if __name__ == "__main__":
    main()
