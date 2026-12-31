"""Exhaust the small Cartesian products and verify each hand answer."""

from itertools import product
from math import prod
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


EXPECTED = {
    "rotated_fields": ((33, 1, -210),),
    "pairwise_only": (),
    "permuted_triples": ((-1, 2, -4774), (0, 2, 6116), (1, 2, 3640)),
    "interior_reuse": ((-5, 4, -72), (2, 1, 350), (6, 4, 36)),
    "cancel_and_zero": ((7, 4, 0), (8, 2, 0), (9, 2, 0)),
    "repeated_first_key": ((34, 48, 4320), (56, 12, -288)),
    "signed_endpoints": ((-2147483648, 1, -9007201398030335),),
    "descendant_filters": ((21, 1, 2640),),
}


def reference(tables, edges, group):
    totals = {}
    for rows in product(*tables):
        if all(rows[parent][a] == rows[child][b]
               for child, (parent, a, b) in enumerate(edges, 1)):
            label = rows[0][group]
            count, total = totals.get(label, (0, 0))
            totals[label] = count + 1, total + prod(row[0] for row in rows)
    return tuple((label, *totals[label]) for label in sorted(totals))


def check(case):
    assert type(case) is tuple and len(case) == 4
    name, tables, edges, group = case
    assert type(name) is str and re.fullmatch(r"[a-z][a-z0-9_]{1,45}", name)
    assert type(tables) is tuple and 1 <= len(tables) <= 12
    assert type(group) is int and 1 <= group <= 3
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    columns = {}
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(i) is int for i in edge)
        parent, a, b = edge
        assert 0 <= parent < child and 1 <= a <= 3 and 1 <= b <= 3
        columns.setdefault(parent, set()).add(a)
    assert {1, 2, 3} in columns.values()
    choices = bound = 1
    for table in tables:
        assert type(table) is tuple and len(table) <= 32
        magnitude = 1
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(i) is int and -(2**31) <= i < 2**31 for i in row)
            magnitude = max(magnitude, abs(row[0]))
        choices *= max(1, len(table))
        bound *= max(1, len(table)) * magnitude
    assert choices <= 20000 and bound <= 2**55
    actual = reference(tables, edges, group)
    assert actual == EXPECTED[name], (name, actual)

    if name == "pairwise_only":
        for omit in range(3):
            survivors = tuple(
                row for row in tables[0]
                if all(row[a] == tables[i + 1][0][b]
                       for i, (_, a, b) in enumerate(edges) if i != omit)
            )
            assert len(survivors) == 1


def main():
    batch = tuple(cases())
    assert len(batch) == 8 and batch == tuple(cases())
    for case in batch:
        check(case)
    assert {case[0] for case in batch} == set(EXPECTED)
    print("All eight cases match their hand answers")


if __name__ == "__main__":
    main()
