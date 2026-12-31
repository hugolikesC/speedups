"""Validate the input bounds and compare every hand answer with direct enumeration."""

import re
import sys
from itertools import product
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def reference(tables, edges, group):
    totals = {}
    for rows in product(*tables):
        if all(rows[p][a] == rows[child][b]
               for child, (p, a, b) in enumerate(edges, 1)):
            label = rows[0][group]
            count, total = totals.get(label, (0, 0))
            totals[label] = count + 1, total + prod(row[0] for row in rows)
    return tuple((label, *totals[label]) for label in sorted(totals))


def validate(case):
    assert type(case) is tuple and len(case) == 4
    label, tables, edges, group = case
    assert type(label) is str and re.fullmatch(r"[a-z][a-z0-9_]{1,45}", label)
    assert type(tables) is tuple and 1 <= len(tables) <= 12
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    assert type(group) is int and 1 <= group <= 3
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(k) is int for k in edge)
        parent, a, b = edge
        assert 0 <= parent < child and 1 <= a <= 3 and 1 <= b <= 3
    size = bound = 1
    for table in tables:
        assert type(table) is tuple and len(table) <= 32
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(k) is int and -(2**31) <= k < 2**31 for k in row)
        scale = max((abs(row[0]) for row in table), default=1)
        size *= max(1, len(table))
        bound *= max(1, len(table)) * max(1, scale)
    assert size <= 20000 and bound <= 2**55

    # Each case separates siblings or crosses two edges in the input order.
    parents = tuple(edge[0] for edge in edges)
    separated = any(parents[i] != parents[i - 1] and parents[i] in parents[:i - 1]
                    for i in range(1, len(parents)))
    arcs = tuple((p, c) for c, p in enumerate(parents, 1))
    crossing = any(p < q < c < d for p, c in arcs for q, d in arcs)
    assert separated or crossing


def main():
    braid = ((-3, 1, -10), (0, 1, 84), (12, 1, -252))
    answers = {
        "after_grandchild": ((30, 1, -30),),
        "braid": braid,
        "renumbered_braid": braid,
        "cancelled_tail": ((44, 8, 0),),
        "late_shared_key": ((7, 2, -72),),
        "split_witness": (),
        "return_to_middle": ((0, 4, 48),),
        "twelve_tables": ((-(2**31), 2048, 2**54), (2**31 - 1, 2048, -(2**54))),
    }
    batch = tuple(cases())
    assert len(batch) == 8 and batch == tuple(cases())
    for case in batch:
        validate(case)
        label, tables, edges, group = case
        observed = reference(tables, edges, group)
        assert observed == answers.pop(label), (label, observed)
    assert not answers
    print("All eight cases match the hand answers.")


if __name__ == "__main__":
    main()
