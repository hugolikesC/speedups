"""Verify input constraints and compare all cases to explicit enumeration."""

import re
import sys
from itertools import product
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


EXPECTED = {
    "paired_keys": ((42, 7, 81),),
    "crossed_keys": ((42, 5, 73),),
    "split_support": (),
    "signed_groups": ((-7, 2, -2), (0, 2, 0), (7, 2, 2)),
    "shared_column": ((9, 2, -58),),
    "internal_bridge": ((-1, 2, 208), (9, 4, 17)),
    "signed_cube": ((0, 4, 4), (1, 4, 4)),
    "filtered_branches": ((42, 2, 0),),
}


def enumerate_choices(tables, edges, group):
    products = {}
    for choice in product(*tables):
        if all(choice[p][a] == choice[c][b] for c, (p, a, b) in enumerate(edges, 1)):
            products.setdefault(choice[0][group], []).append(prod(row[0] for row in choice))
    return tuple((k, len(ws), sum(ws)) for k, ws in sorted(products.items()))


def check_shape(tables, edges, group):
    assert type(tables) is tuple and 1 <= len(tables) <= 12
    assert type(group) is int and 1 <= group <= 3
    assert type(edges) is tuple and len(edges) + 1 == len(tables)
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(x) is int for x in edge)
        parent, a, b = edge
        assert 0 <= parent < child and 1 <= a <= 3 and 1 <= b <= 3
    size = bound = 1
    for table in tables:
        assert type(table) is tuple and len(table) <= 32
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -(2**31) <= x < 2**31 for x in row)
        size *= max(1, len(table))
        peak = max((abs(row[0]) for row in table), default=1)
        bound *= max(1, len(table)) * max(1, peak)
    assert size <= 20_000 and bound <= 2**55


def main():
    inputs = tuple(cases())
    assert len(inputs) == 8 and inputs == tuple(cases())
    by_name = {}
    for case in inputs:
        assert type(case) is tuple and len(case) == 4
        label, tables, edges, group = case
        assert type(label) is str and re.fullmatch(r"[a-z][a-z0-9_]{1,45}", label)
        assert label not in by_name
        check_shape(tables, edges, group)
        result = enumerate_choices(tables, edges, group)
        assert result == EXPECTED[label], (label, result)
        by_name[label] = tables

    paired = by_name["paired_keys"]
    crossed = by_name["crossed_keys"]
    assert paired[1:] == crossed[1:]
    for column in (2, 3):
        first = sorted((row[0], row[1], row[column]) for row in paired[0])
        second = sorted((row[0], row[1], row[column]) for row in crossed[0])
        assert first == second
    assert EXPECTED["paired_keys"] != EXPECTED["crossed_keys"]
    print("All eight cases passed exhaustive checks")


if __name__ == "__main__":
    main()
