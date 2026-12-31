"""Verify the input contract and hand answers by full enumeration."""

import sys
from itertools import product
from math import prod
from pathlib import Path
from re import fullmatch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


EXPECTED = {
    "balanced_twins": ((-5, 2, 0),),
    "uneven_copies": ((-5, 4, 30), (17, 5, 10)),
    "independent_siblings": ((-3, 24, -72),),
    "zero_or_missing": ((-2147483648, 4, 0), (19, 1, 0), (2147483647, 1, -18)),
    "mixed_subtree": ((-6, 5, 70), (8, 2, 0)),
    "low_bit_after_cancellation": ((-7, 3, 134217729),),
    "opposite_group_residues": ((-9, 4, 6), (6, 7, 0)),
    "fanout_sign_parity": ((5, 19683, -39366),),
}


def exhaustive(tables, edges, group):
    totals = {}
    for rows in product(*tables):
        if all(rows[p][a] == rows[c][b] for c, (p, a, b) in enumerate(edges, 1)):
            key = rows[0][group]
            count, total = totals.get(key, (0, 0))
            totals[key] = count + 1, total + prod(row[0] for row in rows)
    return tuple((key, *totals[key]) for key in sorted(totals))


def validate(tables, edges, group):
    assert type(tables) is tuple and 1 <= len(tables) <= 12
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    assert type(group) is int and 1 <= group <= 3
    parents = set()
    for c, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(x) is int for x in edge)
        p, a, b = edge
        assert 0 <= p < c and 1 <= a <= 3 and 1 <= b <= 3
        parents.add(p)

    size = bound = 1
    for i, table in enumerate(tables):
        assert type(table) is tuple and len(table) <= 32
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -(2**31) <= x < 2**31 for x in row)
        if i not in parents:
            assert any(w != 0 and (-w, x, y, z) in table for w, x, y, z in table)
        length = max(1, len(table))
        size *= length
        bound *= length * max(1, max((abs(r[0]) for r in table), default=1))
    assert size <= 20000 and bound <= 2**55
    return size, bound


def main():
    inputs = tuple(cases())
    assert len(inputs) == 8 and inputs == tuple(cases())
    labels = set()
    sizes = []
    bounds = []
    for item in inputs:
        assert type(item) is tuple and len(item) == 4
        label, tables, edges, group = item
        assert type(label) is str and fullmatch(r"[a-z][a-z0-9_]{1,45}", label)
        assert label not in labels
        labels.add(label)
        size, bound = validate(tables, edges, group)
        sizes.append(size)
        bounds.append(bound)
        assert exhaustive(tables, edges, group) == EXPECTED[label], label
        reversed_rows = tuple(t[::-1] for t in tables)
        assert exhaustive(reversed_rows, edges, group) == EXPECTED[label], label
    assert labels == EXPECTED.keys()
    print(len(inputs), "cases passed in both row orders")
    print("Largest Cartesian product", max(sizes))
    print("Largest absolute bound", max(bounds))


if __name__ == "__main__":
    main()
