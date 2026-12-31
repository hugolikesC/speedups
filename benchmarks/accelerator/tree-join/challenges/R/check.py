"""Check the bounds and compare every case with exhaustive row selection."""

import re
import sys
from itertools import product
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases

LOW, HIGH = -(1 << 31), (1 << 31) - 1
LEAF_SUM = 4 * (1 << 20) - 1
EXPECTED = {
    "copies_root_positions": ((-3, 16, 32), (0, 4, 0), (4, 12, 0)),
    "copies_shared_groups": ((LOW, 8, -20), (HIGH, 12, 45)),
    "copies_sibling_roles": ((-7, 9, 18), (0, 4, -32), (9, 6, -36)),
    "copies_reverse_chain": ((-1, 18, 36), (0, 4, -48), (1, 3, 27)),
    "copies_zero_subtotals": ((-1, 18, 0), (0, 4, 0), (1, 9, 0)),
    "copies_split_matches": ((-2, 24, -144), (8, 12, -144)),
    "copies_odd_total": (
        (LOW, 12, (3 * HIGH - 2) * LEAF_SUM), (HIGH, 4, LOW * LEAF_SUM)
    ),
    "copies_twelve_tables": (
        (-9, 5 * 2**11, -5 * 4**11), (9, 4 * 2**11, 4 * 4**11)
    ),
}


def exhaustive(tables, edges, group):
    totals = {}
    for chosen in product(*tables):
        if any(chosen[p][a] != chosen[c][b] for c, (p, a, b) in enumerate(edges, 1)):
            continue
        key = chosen[0][group]
        n, total = totals.get(key, (0, 0))
        totals[key] = n + 1, total + prod(row[0] for row in chosen)
    return tuple((k, *totals[k]) for k in sorted(totals))


def validate(case):
    assert type(case) is tuple and len(case) == 4
    label, tables, edges, group = case
    assert type(label) is str and re.fullmatch(r"[a-z][a-z0-9_]{1,45}", label)
    assert type(group) is int and 1 <= group <= 3
    assert type(tables) is tuple and 1 <= len(tables) <= 12
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for c, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(v) is int for v in edge)
        p, a, b = edge
        assert 0 <= p < c and 1 <= a <= 3 and 1 <= b <= 3

    size = bound = 1
    for table in tables:
        assert type(table) is tuple and len(table) <= 32
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and LOW <= v <= HIGH for v in row)
        size *= max(1, len(table))
        bound *= max(1, len(table)) * max(1, max((abs(r[0]) for r in table), default=1))
    assert size <= 20_000 and bound <= 2**55


def main():
    items = tuple(cases())
    assert len(items) == 8 and items == tuple(cases())
    assert {item[0] for item in items} == set(EXPECTED)
    for case in items:
        validate(case)
        label, tables, edges, group = case
        expected = EXPECTED[label]
        assert exhaustive(tables, edges, group) == expected, label

        # Move rows and give each occurrence a separate tuple object.
        moved = tuple(tuple(tuple(list(r)) for r in t[1::2] + t[::2]) for t in tables)
        assert exhaustive(moved, edges, group) == expected, label

        # Every example should expose a mistaken conversion to set semantics.
        reduced = tuple(tuple(dict.fromkeys(t)) for t in tables)
        assert exhaustive(reduced, edges, group) != expected, label
    print("All eight cases passed, including reordering and duplicate removal controls.")


if __name__ == "__main__":
    main()
