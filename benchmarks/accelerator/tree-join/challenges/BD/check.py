"""Check shapes, swap invariants and all eight hand-computed answers."""

import os
import re
import sys
from itertools import product
from math import prod

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import cases


def reference(tables, edges, group):
    by_label = {}
    for rows in product(*tables):
        if all(rows[p][a] == rows[c][b] for c, (p, a, b) in enumerate(edges, 1)):
            label = rows[0][group]
            count, total = by_label.get(label, (0, 0))
            by_label[label] = count + 1, total + prod(row[0] for row in rows)
    return tuple((k, *by_label[k]) for k in sorted(by_label))


def validate(case):
    assert type(case) is tuple and len(case) == 4
    label, tables, edges, group = case
    assert type(label) is str and re.fullmatch(r"[a-z][a-z0-9_]{1,45}", label)
    assert type(tables) is tuple and 1 <= len(tables) <= 12
    assert type(group) is int and 1 <= group <= 3
    combinations = bound = 1
    for table in tables:
        assert type(table) is tuple and len(table) <= 32
        peak = 1
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -(2**31) <= v < 2**31 for v in row)
            peak = max(peak, abs(row[0]))
        combinations *= max(1, len(table))
        bound *= max(1, len(table)) * peak
    assert combinations <= 20_000 and bound <= 2**55
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for c, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(v) is int for v in edge)
        p, a, b = edge
        assert 0 <= p < c and 1 <= a <= 3 and 1 <= b <= 3


def verify_swap(base, variant):
    name, tables, edges, group = base
    other, data, swapped, column = variant
    assert other == name + "_swapped" and tables == data and group == column
    i, j = (k for k in range(len(edges)) if edges[k] != swapped[k])
    parent, a, b = edges[i]
    p, x, y = edges[j]
    assert parent == p and a != x
    assert swapped[i] == (parent, x, b) and swapped[j] == (parent, a, y)
    assert any(q == p and k not in (i, j) and s in (a, x)
               for k, (q, s, _) in enumerate(edges))


def check():
    low, high = -(2**31), 2**31 - 1
    expected = {
        "negative_keys": ((10, 4, -8), (20, 1, -60), (30, 2, -60)),
        "negative_keys_swapped": ((10, 1, 15), (20, 4, 32), (30, 2, -60)),
        "group_key": ((5, 2, 0), (7, 1, 0)),
        "group_key_swapped": ((5, 2, 48), (7, 1, 0)),
        "internal_extremes": ((low, 2, 288), (high, 2, -480)),
        "internal_extremes_swapped": ((high, 1, -60),),
        "descendant_veto": (),
        "descendant_veto_swapped": ((-91, 2, 420), (91, 2, -1260)),
    }
    batch = tuple(cases())
    assert len(batch) == 8 and batch == tuple(cases())
    for case in batch:
        validate(case)
        name, tables, edges, group = case
        actual = reference(tables, edges, group)
        assert actual == expected[name], (name, actual)
    assert {case[0] for case in batch} == set(expected)
    for base, variant in zip(batch[::2], batch[1::2]):
        verify_swap(base, variant)
        assert expected[base[0]] != expected[variant[0]]


if __name__ == "__main__":
    check()
    print("All eight exhaustive checks passed")
