"""Check the contract and every hand answer by exhaustive selection."""

import re
import sys
from itertools import product
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


EXPECTED = {
    "fork_owns_leaf": ((-11, 1, -20),),
    "chain_owns_leaf": ((22, 1, 63),),
    "interleaved_owners": ((17, 1, 924),),
    "shifted_parent_rows": ((60, 1, 60), (70, 1, -15)),
    "split_witnesses": (),
    "late_reversal": ((12, 1, 720),),
    "zero_weight_support": ((-10, 6, 0), (50, 1, 0)),
    "opposite_mask_ends": ((-(1 << 31), 1, 63), ((1 << 31) - 1, 1, -110)),
}


def validate(case):
    assert type(case) is tuple and len(case) == 4
    label, tables, edges, group = case
    assert type(label) is str and re.fullmatch(r"[a-z][a-z0-9_]{1,45}", label)
    assert type(tables) is tuple and 1 <= len(tables) <= 12
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    assert type(group) is int and 1 <= group <= 3
    choices = bound = 1
    for table in tables:
        assert type(table) is tuple and len(table) <= 32
        maximum = 1
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -(1 << 31) <= v < 1 << 31 for v in row)
            maximum = max(maximum, abs(row[0]))
        size = max(1, len(table))
        choices *= size
        bound *= size * maximum
    assert choices <= 20_000 and bound <= 1 << 55, label
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(v) is int for v in edge)
        parent, a, b = edge
        assert 0 <= parent < child and 1 <= a <= 3 and 1 <= b <= 3


def exhaustive(tables, edges, group):
    totals = {}
    for rows in product(*tables):
        if any(rows[p][a] != rows[c][b] for c, (p, a, b) in enumerate(edges, 1)):
            continue
        label = rows[0][group]
        count, total = totals.get(label, (0, 0))
        totals[label] = count + 1, total + prod(row[0] for row in rows)
    return tuple((key, *totals[key]) for key in sorted(totals))


def check():
    entries = tuple(cases())
    assert entries == tuple(cases()) and len(entries) == 8
    assert {item[0] for item in entries} == set(EXPECTED)
    for item in entries:
        validate(item)
        label, tables, edges, group = item
        assert exhaustive(tables, edges, group) == EXPECTED[label], label
        reversed_rows = tuple(table[::-1] for table in tables)
        assert exhaustive(reversed_rows, edges, group) == EXPECTED[label], label

        if label == "split_witnesses":
            for c, (p, a, b) in enumerate(edges, 1):
                assert {r[a] for r in tables[p]} & {r[b] for r in tables[c]}

    # A wrong choice of owner still leaves one plausible leaf. Even if
    # the true edges are applied afterwards, the lost row is unrecoverable.
    assert entries[0][1] == entries[1][1]
    for label, tables, edges, group in entries[:2]:
        owner, a, b = edges[-1]
        for guess in (0, 1):
            domain = {r[a] for r in tables[guess]}
            kept = tuple(r for r in tables[2] if r[b] in domain)
            assert len(kept) == 1
            answer = exhaustive(tables[:2] + (kept,), edges, group)
            assert answer == (EXPECTED[label] if guess == owner else ()), label


if __name__ == "__main__":
    check()
