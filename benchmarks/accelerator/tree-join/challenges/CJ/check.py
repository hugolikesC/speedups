"""Check the input bounds and confirm every hand result by enumeration."""

import os
import re
import sys
from itertools import product
from math import prod

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import cases


def reference(tables, edges, group):
    totals = {}
    for rows in product(*tables):
        if all(rows[p][a] == rows[c][b] for c, (p, a, b) in enumerate(edges, 1)):
            label = rows[0][group]
            count, total = totals.get(label, (0, 0))
            totals[label] = count + 1, total + prod(row[0] for row in rows)
    return tuple((label, *totals[label]) for label in sorted(totals))


def validate(tables, edges, group):
    assert type(tables) is tuple and 1 <= len(tables) <= 12
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    assert type(group) is int and 1 <= group <= 3
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(x) is int for x in edge)
        parent, a, b = edge
        assert 0 <= parent < child and 1 <= a <= 3 and 1 <= b <= 3
    choices = bound = 1
    for table in tables:
        assert type(table) is tuple and len(table) <= 32
        largest = 1
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -(2**31) <= v < 2**31 for v in row)
            largest = max(largest, abs(row[0]))
        choices *= max(1, len(table))
        bound *= max(1, len(table)) * largest
    assert choices <= 20_000 and bound <= 2**55


def main():
    expected = {
        "empty_root": (),
        "zero_root": ((0, 1, 0),),
        "empty_root_with_children": (),
        "present_zero": ((-4, 1, -6),),
        "absent_zero": (),
        "zero_gap": ((0, 2, 24), (9, 1, 10)),
        "cancel_siblings": ((0, 8, 0), (1, 1, 16)),
        "pruned_zero_link": ((-2, 1, 0), (0, 1, -30)),
    }
    inputs = tuple(cases())
    assert len(inputs) == 8 and inputs == tuple(cases())
    seen = set()
    for case in inputs:
        assert type(case) is tuple and len(case) == 4
        label, tables, edges, group = case
        assert type(label) is str and re.fullmatch(r"[a-z][a-z0-9_]{1,45}", label)
        assert label not in seen
        seen.add(label)
        validate(tables, edges, group)
        assert reference(tables, edges, group) == expected[label], label
    assert seen == expected.keys()
    print("All eight cases passed validation and exhaustive checks")


if __name__ == "__main__":
    main()
